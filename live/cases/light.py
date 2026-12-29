import subprocess
import time
from contextlib import contextmanager

import common
from rig import Broken, case, end_of, start, until


@contextmanager
def running(g):
    log = g.folder / "runner.txt"
    process = start([common.ROOT / "tools/light", g.case.script, "--server", f"{g.case.address}:{g.server.port}"], g.folder, log)

    def lines():
        return log.read_text(errors="replace")

    try:
        until(lambda: "Errand started" in lines() or process.poll() is not None, 90, "starting the script")
        if process.poll() is not None:
            raise Broken(lines()[-600:])
        yield process, lines
        g.check("the runner ends cleanly", process.wait(60) == 0, lines())
    except subprocess.TimeoutExpired:
        raise Broken("The runner did not stop.")
    finally:
        if process.poll() is None:
            end_of(process, 0)


@case("live.errand", single=False, runner=True)
def light_kick(g):
    """Comes back after a kick without the game, and finishes."""
    with running(g) as (_, lines):
        g.tell("kick Dev Come back later")
        until(lambda: "Errand: done" in lines(), 60, "finishing after the kick")
        g.check("he joined twice", g.server.text().count("Dev joined the game") == 2)
        g.check("he says why he left and when he comes back", "Come back later Trying again in 10 seconds." in lines(), lines())


@case("live.errand", single=False, runner=True)
def light_term(g):
    """SIGTERM logs the player without the game out, also when it comes several times."""
    with running(g) as (process, lines):
        began = time.monotonic()
        for _ in range(50):
            process.terminate()
        process.wait(15)
        g.check("it stopped in time", time.monotonic() - began < 15)
        g.check("he left", until(lambda: "Dev left the game" in g.server.text(), 5, "leaving"), lines())
