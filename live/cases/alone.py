import os
import re
import shutil
import signal
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import common
from rig import Broken, Server, case, start, the_world, until


@case("live.errand", single=False, alone=True)
def alone_hurt(g):
    """Gets away from a zombie, eats, heals and finishes the job."""
    g.flat(length=36)
    g.tell("difficulty normal", "time set midnight", "fill -32 150 -32 32 150 32 stone", "clear Dev",
           "effect give Dev hunger 9 200 true")
    g.give(1, "bread", 12)
    until(lambda: g.me.ticks()[-1].food < 17, 8, "hunger")
    g.tell("effect clear Dev")
    g.play()
    g.tell("summon zombie 2.5 151 0.5", "damage Dev 15 minecraft:generic")
    until(lambda: abs(g.where()[0] - 2.5) > 9, 8, "running away")
    g.tell("kill @e[type=zombie]")
    g.check("the script ends", g.finish(36) == "Errand: done", g.lines())
    g.check("he ate", g.bag().get("bread", 0) < 12)
    g.check("he healed and continued", "well enough to go on" in g.lines() and g.lines().count("first line") == 1, g.lines())


def die(g, instant):
    g.flat(length=36)
    g.tell("clear Dev", "spawnpoint Dev 28 151 0", "gamerule keep_inventory false",
           f"gamerule immediate_respawn {str(instant).lower()}")
    g.give(1, "diamond", 3)
    g.play()
    g.tell("kill Dev")
    g.check("he comes back", g.wait_for("back in the world", 10), g.lines())


@case("live.errand", single=False, alone=True, light=True)
def alone_death(g):
    """Respawns, collects the diamonds and starts over."""
    die(g, False)
    g.check("he pressed respawn", "pressed respawn" in g.lines(), g.lines())
    g.check("the script ends", g.finish(25) == "Errand: done", g.lines())
    g.check("he has the diamonds", g.bag().get("diamond") == 3 and "diamonds 3" in g.lines())
    g.check("he started over", g.lines().count("first line") == 2, g.lines())


@case("live.errand", single=False, alone=True, light=True)
def alone_twice(g):
    """Dies on the way back and leaves the diamonds behind."""
    die(g, True)
    until(lambda: 10 < g.where()[0] < 22, 10, "walking back")
    g.tell("kill Dev")
    g.check("the script ends", g.finish(16) == "Errand: done", g.lines())
    g.check("he gave up the trip", "died on the way back, leaving my things there" in g.lines(), g.lines())
    g.check("he stayed at spawn", g.where()[0] > 26 and "diamond" not in g.bag())


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


@contextmanager
def running(g, *extra):
    log = g.folder / "runner.txt"
    if g.single:
        world = g.folder / "Dev/game/saves/lab"
        shutil.copytree(the_world(), world)
        target = ["--world", world]
    else:
        target = ["--server", f"{g.case.address}:{g.server.port}", "--name", "Dev"]
    process = start([common.ROOT / "tools/alone", g.case.script, *target, "--log", g.folder / "copy.txt", *extra], g.folder, log)

    def lines():
        return log.read_text(errors="replace")

    try:
        until(lambda: "Errand started" in lines() or process.poll() is not None, 70, "starting the script")
        if process.poll() is not None:
            raise Broken(lines()[-600:])
        yield process, lines
        g.check("the runner ends cleanly", process.wait(75) == 0, lines())
        g.check("the log matches the output", (g.folder / "copy.txt").read_text() == lines())
    except subprocess.TimeoutExpired:
        raise Broken("The runner did not stop.")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        for pid in map(int, re.findall(r"Game process (\d+)", lines())):
            left = alive(pid)
            g.check("the game is gone", not left, pid)
            if left:
                os.killpg(pid, signal.SIGKILL)


def came_back(g, lines):
    until(lambda: "Errand: done" in lines(), 65, "finishing after the restart")
    g.check("he joined twice", g.server.text().count("Dev joined the game") == 2)
    g.check("he started twice", lines().count("Errand started") == 2, lines())
    g.check("he waited ten seconds", "Trying again in 10 seconds" in lines())
    g.check("one warning", lines().count("Many servers forbid bots") == 1)


@case("live.errand", single=False, runner=True, address="2130706433")
def alone_kick(g):
    """Answers the server question, returns after a kick and finishes."""
    with running(g) as (_, lines):
        g.tell("kick Dev Come back later")
        came_back(g, lines)
        g.check("he answered each time", lines().count("asks first") == 2, lines())


@case("live.errand", single=False, runner=True, more="view-distance=5\nsimulation-distance=5")
def alone_restart(g):
    """Joins the same server after it stops and starts."""
    with running(g) as (_, lines):
        g.server.stop()
        g.server = Server(g.server.folder, g.case.more, g.server.port)
        came_back(g, lines)


@case("live.errand", server=False, runner=True)
def alone_software(g):
    """Runs a saved world with no display or graphics card."""
    with running(g, "--no-gpu") as (_, lines):
        pid = int(re.search(r"Game process (\d+)", lines()).group(1))
        proc = Path("/proc") / str(pid)
        devices = [str(f.resolve()) for f in (proc / "fd").iterdir()]
        g.check("no graphics device", not any(d.startswith(("/dev/dri/", "/dev/nvidia")) for d in devices))
        g.check("Mesa is loaded", "libGLX_mesa" in (proc / "maps").read_text() or "libEGL_mesa" in (proc / "maps").read_text())
    g.check("the script ends", "Errand: done" in lines(), lines())


@case("live.errand", single=False, runner=True)
def alone_term(g):
    """SIGTERM logs the player out and leaves no game behind, also when it comes several times."""
    with running(g) as (process, lines):
        began = time.monotonic()
        for _ in range(50):
            process.terminate()
        process.wait(15)
        g.check("it stopped in time", time.monotonic() - began < 15)
        g.check("he left cleanly", "Dev left the game" in g.server.text(), lines())
