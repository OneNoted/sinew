import math
import time

from rig import case, held


def nap(g, seconds):
    """Waits for some seconds of game time, which runs slower while the film is made."""
    time.sleep(seconds * g.me.slower)


def until_it_walks(g):
    while "forward" not in held(g.me.ticks()[-1]):
        time.sleep(0.05)


def look_around(g):
    """The player moves the mouse to one side and back, in small steps like a hand does."""
    before = 0
    for step in range(1, 61):
        now = 330 * math.sin(step / 60 * math.pi) ** 2 * (1 if step < 30 else 0.6)
        g.me.pull(round(now - before), round(math.cos(step / 60 * math.pi) * 2))
        before += round(now - before)
        nap(g, 1 / 30)


@case("live.little_wood", places=((324, 320),), single=False, wide=True, named=True)
def film(g):
    """One film with sixty pictures a second: start, take over, going on and the end. It only plays when it is named."""
    g.stand()
    g.tell("clear Dev")
    g.give(0, "iron_axe")
    g.give(8, "bread", 16)
    chest = g.put("chest", dx=1, dz=2)
    g.tell("execute as Dev at @s run tp @s ~ ~ ~ 60 4")
    time.sleep(12)
    with g.film("film", rate=1.5):
        nap(g, 1.5)
        g.play()
        until_it_walks(g)
        nap(g, 1.1)
        look_around(g)
        nap(g, 1.5)
        g.me.press("K")
        said = g.finish(60 * g.me.slower)
        nap(g, 3)
    g.check("the script says it is done", said == "Little wood: done", said)
    g.check("it was taken over once", sum("you have control" in line for line in g.lines()) == 1, g.lines())
    logs = g.saved().items(chest)
    g.check("the logs are in the chest", logs.get("oak_log", 0) >= 6, logs)
