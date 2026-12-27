import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import common
from rig import Broken, CASES, Game, Server, the_world, until
from cases import areas, work
from cases.swarm import query, status
from world import World


class Wire(Game):
    name = "Dev"

    def hover(self, one, x, y, z):
        self.tell("gamemode spectator Dev", f"tp Dev {x} {y} {z}")
        self.where()
        until(lambda: self.ask(f"execute if loaded {int(x)} {int(y)} {int(z)}", r"Test (passed|failed)").group(1) == "passed", 30, "chunk load")
        time.sleep(2)

    def land(self, one, command):
        self.tell(command, "gamemode survival Dev")
        self.where()
        time.sleep(1)

    def lines(self):
        lines = (self.folder / "client.log").read_text().splitlines()
        if self.client.poll() is not None:
            raise Broken("\n".join(lines[-12:]))
        return [s.removeprefix("Dev ") for s in lines]

    def play(self, key="K"):
        self.where()
        time.sleep(0.6)
        self.began = time.monotonic()
        self.tell("say sinew-go")

    def finish(self, seconds):
        line = until(lambda: next((s for s in self.lines() if s.startswith("result Dev ")), None), seconds, "script result")
        self.ended = time.monotonic()
        print(line, f"{self.ended - self.began:.2f} seconds", flush=True)
        return "Clearing: " + line.split(": ", 1)[1].split(" ticks ")[0]

    def table(self):
        y = self.flat()
        self.tell("clear Dev", f"setblock 2 {y} 0 crafting_table")
        self.give(0, "oak_planks", 3)
        self.give(1, "stick", 2)
        self.play()
        end = self.finish(45)
        bag = self.bag()
        self.check("finished", end == "Clearing: done", end)
        self.check("crafted a pick", bag.get("wooden_pickaxe") == 1, bag)

    def natural(self, script):
        self.stand()
        self.tell("clear Dev")
        for i in range(3):
            self.give(i, "diamond_axe")
        self.give(8, "bread", 64)
        chest = work.chest_beside(self)
        self.play()
        end = self.finish(280)
        self.check("finished", end == "Clearing: done", end)
        bag = self.bag()
        print("bag", bag, flush=True)
        if script == "lumber":
            self.check("crafted a table", bag.get("crafting_table") == 1, bag)
            items = self.ask("data get block %d %d %d Items" % chest, r"block data: (\[.*\])").group(1)
            print("chest", items, flush=True)
            self.check("logs in the chest", "minecraft:oak_log" in items and sum(map(int, re.findall(r"count: (\d+)", items))) >= 16, items)

    def run(self, binary, script, args):
        self.me = self
        shutil.copytree(the_world(), self.folder / "server/world")
        self.server = Server(self.folder / "server")
        try:
            cmd = [binary, "--server", f"localhost:{self.server.port}", "--name", self.name, "--single", "--wait", "--script", script, *args]
            with (self.folder / "client.log").open("w") as stream:
                self.client = subprocess.Popen(cmd, cwd=common.ROOT, stderr=stream, stdout=stream)
                try:
                    until(lambda: any(s.startswith("ready 1 ") for s in self.lines()), 60, "join")
                    if script == "craft":
                        self.table()
                    elif self.case and self.case.script == "live.clearing":
                        self.case.play(self)
                    else:
                        self.natural(script)
                    failed = [check for check in self.checks if not check[1]]
                    print(self.folder.name, len(self.checks), "checks", failed, flush=True)
                    if failed:
                        raise AssertionError(failed)
                finally:
                    self.client.terminate()
                    self.client.wait(10)
        finally:
            self.server.stop()
        if self.folder.name == "real-forest":
            world = World(self.folder / "server/world")
            left = [(x, y, z) for x, y, z in world.find("_log", (300, 65, 300), 60)
                    if 280 <= x <= 320 and 50 <= y <= 110 and 280 <= z <= 320]
            print("remaining logs", left, flush=True)


def walk(folder, binary, count, distance):
    shutil.copytree(the_world(), folder / "server/world")
    server = Server(folder / "server", "max-players=110\nview-distance=4\nsimulation-distance=3\n", heap="4G")
    log = folder / "client.log"
    try:
        server.tell("gamerule spawn_mobs false")
        cmd = [binary, "--server", f"localhost:{server.port}", "--bots", str(count), "--wait",
               "--script", "spread", "--to", f"{distance} 64 0"]
        with log.open("w") as stream:
            client = subprocess.Popen(cmd, cwd=common.ROOT, stderr=stream, stdout=stream)

            def read():
                text = log.read_text()
                if client.poll() is not None or "left Worker" in text:
                    raise Broken(text[-1600:])
                return text

            try:
                until(lambda: f"ready {count} " in read(), 120, "all players ready")
                print(next(s for s in read().splitlines() if s.startswith("ready ")), flush=True)
                memory, cpu = status(client)
                start = time.monotonic()
                server.tell("say sinew-go")
                peak = memory
                while read().count("result Worker") < count:
                    peak = max(peak, status(client)[0])
                    if time.monotonic() - start > 180:
                        raise Broken(read()[-1600:])
                    time.sleep(0.1)
                elapsed = time.monotonic() - start
                core = (status(client)[1] - cpu) / elapsed
                print(f"{elapsed:.2f} seconds, {memory/1e6:.2f} MB ready, {peak/1e6:.2f} MB peak, {core:.4f} cores", flush=True)
                for line in read().splitlines():
                    if line.startswith(("ticks ", "mean_ns ")) or line.startswith("result ") and "done ticks" not in line:
                        print(line, flush=True)
                coords = query(server, [f"data get entity Worker{i+1} Pos" for i in range(count)],
                               r"Worker(\d+) has the following entity data: \[(\S+)d, (\S+)d, (\S+)d\]", count)
                there = sum(abs(float(x) - (distance + (int(i) - 1) % 10 + 0.5)) < 1 and
                            abs(float(z) - ((int(i) - 1) // 10 + 0.5)) < 1 for i, x, y, z in coords)
                corrections = sum(map(int, re.findall(r"^result .* corrections (\d+)", read(), re.M)))
                print("movement warnings including join", len(re.findall(r"moved (?:wrongly|too quickly)", server.text())), flush=True)
                print(f"server confirms {there} of {count}, {corrections} corrections", flush=True)
                if there != count or read().count("spread: done ticks") != count or corrections:
                    raise AssertionError("walk")
            finally:
                client.terminate()
                client.wait(10)
    finally:
        server.stop()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path)
    parser.add_argument("cases", nargs="*", default=["diamonds", "mine-store", "protected-vein", "pick-breaks", "fell-forest"])
    args = parser.parse_args()
    base = Path(os.environ.get("TMPDIR", common.WORK))
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        folder = Path(tmp)
        binary = args.binary.resolve() if args.binary else folder / "swarm"
        if not args.binary:
            common.run(common.blood("build", "swarm.main", "-o", binary), check=True)
        for name in args.cases:
            if name in ("walk", "hundred", "one"):
                walk(folder / name, binary, 100 if name == "hundred" else 1, 220 if name == "walk" else 75)
                continue
            game = Wire(CASES.get(name), folder / name, None, False, (300, 300))
            if name == "table":
                game.run(binary, "craft", ["--item", "wooden_pickaxe"])
            elif name == "lumber":
                game.run(binary, "lumber", [])
            elif name == "real-forest":
                game.run(binary, "fell", ["--area", "280 50 280 320 110 320", "--store", "302 65 302"])
            elif name == "fell-forest":
                game.run(binary, "fell", ["--area", "-9 151 2 9 151 17", "--home"])
            elif game.case and game.case.script == "live.clearing":
                store = ["--store", "-2 -32 0"] if name == "mine-store" else []
                game.run(binary, "mine", ["--area", "-2 -33 1 2 -31 14", "--home", *store])
            else:
                parser.error(f"unknown case {name}")


if __name__ == "__main__":
    main()
