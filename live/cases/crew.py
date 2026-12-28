import argparse
import gzip
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root / "tools"), str(root / "live")]

from cases.swarm import SETTINGS as FLAT, status
from rig import Server, until
from world import World, tags

SETTINGS = "view-distance=3\nsimulation-distance=3\nmax-players=110\n"
STORES = [(x, 66, 305) for x in (295, 297, 299, 301, 303)]


def check_progress(lines):
    failures = ("stuck", "nothing happens any more", "i cannot stand still at", "i am shut in at",
                "time limit", "took more than", "digging does nothing", "order interrupted")
    for line in lines.splitlines():
        assert not any(word in line.lower() for word in failures), line


def coords(spot):
    return " ".join(map(str, spot))


def prepare(folder):
    server = Server(folder, SETTINGS, heap="2300M")
    try:
        server.tell("forceload add 224 224 375 375")
        for x, z in [(224, 224), (375, 375), (224, 375), (375, 224)]:
            start = len(server.text())
            for _ in range(90):
                server.tell(f"execute if loaded {x} 64 {z}")
                time.sleep(1)
                if "Test passed" in server.text()[start:]:
                    break
            else:
                raise RuntimeError("terrain unavailable")
        server.tell("setworldspawn 300 70 300")
    finally:
        server.stop()


def houses():
    for x, y, z in [(258, 69, 289), (320, 64, 297)]:
        for i in range(4):
            for j in range(4):
                for h in range(4):
                    corner = i in (0, 3) and j in (0, 3)
                    if h == 3 or (i in (0, 3) or j in (0, 3)) and not (i == 1 and j == 0 and h < 2):
                        yield (x + i, y + h, z + j), "oak_log" if corner and h != 3 else "oak_planks"


def targets(world, mine):
    return {p for p in world.find("iron_ore" if mine else "_log", (300, 35 if mine else 85, 300), 48 if mine else 60)
            if (10 <= p[1] <= 60 and max(p[0], p[2]) < 348 if mine else 50 <= p[1] <= 120)}


def outside_storage(world, mine):
    def amount(stack):
        name = stack["id"]
        wanted = name == "minecraft:raw_iron" if mine else name.endswith("_log")
        return stack.get("count", 1) if wanted else 0

    players = [tags(gzip.decompress(path.read_bytes())) for path in (world.folder / "players/data").glob("*.dat")]
    carried = sum(amount(stack) for player in players for stack in player.get("Inventory", []))
    loose = 0
    for cx in range(14, 24):
        for cz in range(14, 24):
            chunk = world.region_data("entities", cx, cz) or {}
            loose += sum(amount(e["Item"]) for e in chunk.get("Entities", []) if e["id"] == "minecraft:item")
    return carried, loose, sum(p["Health"] > 0 for p in players)


def crafted(world):
    """The planks that went into tools after a death, and the tables, of which each may have left two planks as sticks."""
    bags = [stack for path in (world.folder / "players/data").glob("*.dat") for stack in tags(gzip.decompress(path.read_bytes())).get("Inventory", [])]
    count = lambda end: sum(stack.get("count", 1) for stack in bags if stack["id"].endswith(end))
    return count("_planks") + 4 * count("crafting_table") + 5 * count("wooden_axe"), count("crafting_table")


def run(folder, seed, binary, count, mine, fault, rate, night, limit):
    assert not fault or count >= 20
    shutil.copytree(seed / "world", folder / "world")
    before = targets(World(folder / "world"), mine)
    log = folder / "crew.log"
    settings = SETTINGS + ("difficulty=normal\n" if night else "")
    server = Server(folder, settings, heap="3500M" if count >= 50 else "2300M")
    samples = []
    requested_fault = fault
    prefix = ["mine", "*iron_ore", "--area", "252 10 252 347 60 347"] if mine else ["fell", "--area", "240 50 240 360 120 360"]
    args = [binary, *prefix, "--server", f"localhost:{server.port}", "--bots", str(count), "--wait"]
    try:
        for p in STORES:
            server.tell(f"setblock {coords(p)} chest")
            args += ["--store", coords(p)]
        for p, block in houses():
            server.tell(f"setblock {coords(p)} {block}")
        server.tell("time set noon")
        server.tell("gamerule advance_time false")
        with log.open("w") as out, subprocess.Popen(args, stdout=out, stderr=out) as client:
            try:
                until(lambda: f"ready {count} " in log.read_text() or client.poll() is not None, 120, "all players")
                assert f"ready {count} " in log.read_text()
                tool = "pickaxe" if mine else "axe"
                server.tell(f"give @a netherite_{tool}[enchantments={{efficiency:5}}]")
                server.tell("give @a bread 32")
                if night:
                    server.tell("time set night")
                    server.tell("gamerule advance_time true")
                if rate != 20:
                    server.tell(f"tick rate {rate}")
                time.sleep(1)
                start = time.monotonic()
                cpu = status(client)[1]
                server.tell("time query gametime")
                server.tell("say sinew-go")
                next_query = 2
                while client.poll() is None:
                    elapsed = time.monotonic() - start
                    samples.append((elapsed, *status(client), status(server.process)[0]))
                    if elapsed >= next_query:
                        server.tell("tick query")
                        server.tell("time query gametime")
                        next_query += 5
                    if fault and elapsed >= 12:
                        for i in range(1, 11):
                            server.tell(f"kick Worker{i} shift")
                            server.tell(f"kill Worker{i+10}")
                        fault = False
                    if elapsed >= limit:
                        client.send_signal(2)
                        client.wait(10)
                        break
                    time.sleep(.1)
            finally:
                if client.poll() is None:
                    client.kill()
    finally:
        server.stop()
    world = World(folder / "world")
    left = targets(world, mine) & before
    broken = [p for p, name in houses() if world.block(*p) != name]
    amount = sum(n for p in STORES for name, n in world.items(p).items() if (name == "raw_iron" if mine else name.endswith("_log")))
    carried, loose, alive = outside_storage(world, mine)
    lines = log.read_text()
    times = [int(t) for t in re.findall(r"The game time is (\d+)", server.text())]
    tps = (times[-1] - times[0]) / (next_query - 5) if len(times) > 1 else None
    ms = [float(t) for t in re.findall(r"Average time per tick: ([\d.]+)ms", server.text())]
    ticks = re.findall(r"ticks (\d+) median_ns (\d+) max_ns (\d+) late_ns (\d+)", lines)
    elapsed = samples[-1][0]
    named = {tuple(map(int, point)) for point in re.findall(r"^remaining \S+ (-?\d+) (-?\d+) (-?\d+)$", lines, re.M)}
    unnamed = left - named
    print(dict(bots=count, alive=alive, carried=carried, loose=loose, exit=client.returncode, seconds=round(elapsed, 2), before=len(before), left=len(left),
               unnamed=len(unnamed), broken=len(broken), delivered=amount, per_min=round(60*amount/elapsed, 2),
               MB=round(max(t[1] for t in samples)/1e6, 2), cores=round((samples[-1][2]-cpu)/elapsed, 3),
               server_MB=round(max(t[3] for t in samples)/1e6, 2), server_ms=sum(ms)/len(ms) if ms else None,
               tps=tps, ticks=ticks, results=re.findall(r"^order .*", lines, re.M)), flush=True)
    check_progress(lines)
    assert client.returncode in (0, 1)
    assert re.search(r"^order \d+ done \d+ left \d+ dead \d+ disconnected$", lines, re.M)
    assert tps is not None and abs(tps - rate) < 1
    if requested_fault:
        assert not fault
        assert all(len(re.findall(rf"^loaded Worker{i} ", lines, re.M)) >= 2 for i in range(1, 21))
        assert re.search(r"^order .* 10 dead 10 disconnected$", lines, re.M)
    if night:
        assert times[-1] - times[0] >= 11000
    assert not broken and not unnamed
    assert "No reachable chest" not in lines and "could not reach storage" not in lines
    assert alive == count and not carried and not loose
    planks, tables = crafted(world)
    assert planks <= 4 * (len(before) - amount - len(left)) <= planks + 2 * tables


def supplies(folder, binary, mine, full):
    server = Server(folder, FLAT, heap="1800M")
    log = folder / "crew.log"
    boxes = [(-3, -60, -3), (3, -60, -3)]
    try:
        server.tell("setworldspawn 0 -60 0")
        server.tell("forceload add -32 -32 32 32")
        time.sleep(2)
        server.tell("gamerule random_tick_speed 0")
        order = ["mine", "*iron_ore"] if mine else ["fell"]
        tool = "netherite_pickaxe" if mine else "netherite_axe"
        args = [binary, *order, "--area", "-16 -60 2 16 -45 22", "--wait", "--bots", "2", "--server", f"localhost:{server.port}"]
        for p in boxes:
            server.tell(f"setblock {coords(p)} chest")
            if full:
                for slot in range(27):
                    server.tell(f"item replace block {coords(p)} container.{slot} with cobblestone 64")
            else:
                server.tell(f"item replace block {coords(p)} container.0 with {tool}[enchantments={{efficiency:5}}]")
                server.tell(f"item replace block {coords(p)} container.1 with bread 4")
            args += ["--store", coords(p)]
        for x in (-5, 5):
            if mine:
                server.tell(f"fill {x} -60 4 {x} -59 5 iron_ore")
            else:
                server.tell(f"fill {x-1} -58 3 {x+1} -56 5 oak_leaves[persistent=false,distance=1]")
                server.tell(f"fill {x} -60 4 {x} -57 4 oak_log")
        with log.open("w") as out, subprocess.Popen(args, stdout=out, stderr=out) as client:
            try:
                until(lambda: "ready 2 " in log.read_text(), 45, "both players")
                if full:
                    server.tell(f"give @a {tool}[enchantments={{efficiency:5}}]")
                    server.tell("give @a bread 2")
                server.tell("tick rate 10")
                time.sleep(.5)
                server.tell("say sinew-go")
                assert client.wait(120) == int(full)
            finally:
                if client.poll() is None:
                    client.kill()
    finally:
        server.stop()
    world = World(folder / "world")
    lines = log.read_text()
    check_progress(lines)
    if full:
        assert "No reachable chest has room for" in lines
        assert all(world.items(p) == {"cobblestone": 27*64} for p in boxes)
        return
    assert not world.find("iron_ore" if mine else "_log", (0, -60, 4), 12)
    product = "raw_iron" if mine else "oak_log"
    totals = {name: sum(world.items(p).get(name, 0) for p in boxes) for name in ("bread", tool, product)}
    assert totals == {"bread": 6, tool: 0, product: 8}, totals
    assert "order 2 done 0 left" in lines


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("count", type=int)
    parser.add_argument("--supplies", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--mine", action="store_true")
    parser.add_argument("--fault", action="store_true")
    parser.add_argument("--night", action="store_true")
    parser.add_argument("--rate", type=int, default=20)
    parser.add_argument("--limit", type=int, default=1800)
    args = parser.parse_args()
    if args.supplies or args.full:
        supplies(args.folder, args.binary, args.mine, args.full)
        sys.exit(0)
    seed = Path(os.environ["TMPDIR"]) / "seed"
    if not (seed / "world").exists():
        prepare(seed)
    run(args.folder, seed, args.binary, args.count, args.mine, args.fault, args.rate, args.night, args.limit)
