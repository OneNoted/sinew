import math
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root / "tools"), str(root / "live")]

import common
from rig import Server, case, until

SETTINGS = """level-type=minecraft:flat
generate-structures=false
view-distance=3
simulation-distance=3
max-players=110
"""
STATES = {0: "air", 88: "bedrock", 10: "dirt", 9: "grass_block[snowy=false]", 1: "stone", 3830: "gold_block"}
POINTS = [(x, y, z) for y in range(-64, -47) for z in range(-10, 10) for x in range(-10, 10)]


def query(server, commands, pattern, count=1):
    start = len(server.text())
    for command in commands:
        server.tell(command)

    def done():
        found = re.findall(pattern, server.text()[start:])
        return found if len(found) >= count else None

    return until(done, 20, pattern)


def online(server, count):
    names = query(server, ["list"], r"There are (\d+) of a max of 110 players online: ([^\n]+)")[0]
    assert int(names[0]) == count, names
    return set(names[1].split(", "))


def status(process):
    folder = Path("/proc") / str(process.pid)
    fields = (folder / "stat").read_text().split()
    rss = int((folder / "statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
    return rss, (int(fields[13]) + int(fields[14])) / os.sysconf("SC_CLK_TCK")


def measure(server, client, wait, count, joined):
    memory, ticks = [], []
    began = time.monotonic()
    cpu = status(client)[1]
    for i in range(1, 61):
        time.sleep(max(0, began + i - time.monotonic()))
        memory.append((status(client)[0], status(server.process)[0]))
        if i % 5 == 0:
            ticks.append(float(query(server, ["tick query"], r"Average time per tick: ([\d.]+)ms")[0]))
    cores = (status(client)[1] - cpu) / (time.monotonic() - began)
    times = wait(r"ticks (\d+) median_ns (\d+) max_ns (\d+) late_ns (\d+) bytes (\d+) elapsed_ns (\d+)")[0]
    n, median, maximum, late, size, duration = map(int, times)
    print(f"{count} bots, {joined} ms join, {max(m[0] for m in memory)/1e6:.2f} MB client, {cores:.4f} cores, "
          f"{n} ticks median {median} ns max {maximum} ns max lateness {late} ns, {size*1e9/duration:.0f} B/s, "
          f"{max(m[1] for m in memory)/1e6:.1f} MB server, {sum(ticks)/len(ticks):.3f} ms/tick", flush=True)
    assert n >= count * 1190


def check_map(server, wait):
    def snapshot(pattern):
        line = wait(pattern)[-1]
        return dict(zip(POINTS, map(int, line.split()), strict=True))

    before = snapshot(r"map \d+ \d+ ([\d ]+)\n")
    points = random.Random(779).sample([p for p in POINTS if p[1] <= -59], 1000)
    commands = ["scoreboard objectives add proof dummy", "scoreboard players set matches proof 0"]
    for x, y, z in points:
        commands.append(f"execute if block {x} {y} {z} {STATES[before[x,y,z]]} run scoreboard players add matches proof 1")
    commands.append("scoreboard players get matches proof")
    result = query(server, commands, r"matches has (\d+) \[proof\]")
    assert result == ["1000"], result
    server.tell("fill -5 -57 -8 4 -48 1 stone")
    filled = snapshot(r"map 0 1000 ([\d ]+)\n")
    expected = before.copy()
    for x in range(-5, 5):
        for y in range(-57, -47):
            for z in range(-8, 2):
                expected[x, y, z] = 1
    assert filled == expected
    server.tell("setblock -3 -54 1 gold_block")
    expected[-3, -54, 1] = 3830
    assert snapshot(r"map 1 1000 ([\d ]+)\n") == expected
    print("1000 random block checks, fill and setblock passed", flush=True)


def check_walk(server, wait, count):
    starts = wait(r"loaded (Worker\d+) (\S+) (\S+) (\S+) \d+", count)
    for step, distance in ((50, 10), (220, 0)):
        wait(fr"step {step} Worker\d+ ", count)
        time.sleep(0.3)
        rows = query(server, [f"data get entity {name} Pos" for name, *_ in starts],
                     r"(Worker\d+) has the following entity data: \[([^\]]+)\]", count)
        positions = {name: [float(n.rstrip("d")) for n in values.split(", ")] for name, values in rows}
        for name, x, y, z in starts:
            angle = math.tau * (int(name[6:]) - 1) / count
            expected = (float(x) + distance * math.cos(angle), float(y), float(z) + distance * math.sin(angle))
            assert math.dist(positions[name], expected) < 0.0001, (name, positions[name], expected)
        print(f"server confirmed {count} positions at step {step}", flush=True)


def play(folder, binary, count, walk):
    server = Server(folder / "world", SETTINGS, heap="4G")
    log = folder / "client.log"
    client = None
    try:
        server.tell("setworldspawn 0 -60 0")
        args = [binary, "--server", f"localhost:{server.port}", "--bots", str(count), "--name", "Worker"]
        if walk:
            args.append("--walk")
        elif count == 100:
            args.append("--probe")
        with log.open("w") as out:
            client = subprocess.Popen(args, stdout=out, stderr=out)

        def wait(pattern, n=1):
            def found():
                rows = re.findall(pattern, log.read_text())
                if client.poll() is not None:
                    raise RuntimeError(log.read_text()[-800:])
                return rows if len(rows) >= n else None
            return until(found, 90, pattern)

        joined, decoded, shared = wait(fr"ready {count} join_ms (\d+) chunks \d+ decoded (\d+) shared (\d+)")[0]
        print(f"joined {count}, decoded {decoded}, reused {shared}", flush=True)
        names = {f"Worker{i+1}" for i in range(count)}
        assert online(server, count) == names
        if walk:
            check_walk(server, wait, count)
        else:
            measure(server, client, wait, count, joined)
        assert online(server, count) == names
        if count == 100 and not walk:
            assert int(shared) > 0
            check_map(server, wait)
            server.tell("kick Worker1 end of shift")
            wait("remaining 99 end of shift")
            assert online(server, 99) == names - {"Worker1"}
        server.stop()
        assert client.wait(10) == 0
        lines = log.read_text()
        assert lines.endswith("All connections have closed. 0 chunks remain.\n")
        assert lines.count("teleports 1 corrections 0 ") == count
        assert not re.search(r"Worker\d+ moved (too quickly|wrongly)", server.text())
        print(f"clean stop, {count} bots, no corrections after load", flush=True)
    finally:
        try:
            server.stop()
        finally:
            if client and client.poll() is None:
                client.kill()
                client.wait()


def run_sizes(sizes):
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as work:
        folder = Path(work)
        binary = folder / "swarm"
        common.run(common.blood("build", "swarm.main", "-o", str(binary)), check=True)
        for size in sizes:
            play(folder / size, binary, 100 if size == "walk" else int(size), size == "walk")


SIZES = ["1", "10", "100", "walk"]


@case("", single=False, runner=True, named=True)
def swarm(g):
    """A hundred bodies share their chunks, walk out and back and survive a kick."""
    try:
        run_sizes(SIZES)
    except AssertionError as error:
        g.check("the server and the swarm agree", False, str(error))
    else:
        g.check("the server and the swarm agree", True)


if __name__ == "__main__":
    run_sizes(sys.argv[1:] or SIZES)
