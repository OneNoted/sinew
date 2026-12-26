import math
import time

from cases.walks import LANE, lane, misses
from rig import case, until


@case("live.ladders")
def ladders(g):
    """Up and down two towers with ladders and vines, down a shaft, through a tunnel and up again, there and back."""
    rung, vine = "ladder[facing={}]", "vine[{}=true]"
    lane(
        g, ("stone", -6, 0, 10, 6, 7, 14), (rung.format("north"), 0, 0, 9, 0, 7, 9), (rung.format("south"), 2, 1, 15, 2, 7, 15),
        ("stone", -6, 0, 22, 6, 5, 26), (vine.format("south"), -1, 0, 21, 1, 5, 21), (vine.format("north"), -2, 0, 27, 0, 5, 27),
        ("stone", -6, 0, 40, 6, 9, 40), ("air", 0, -8, 35, 0, -1, 35), ("air", 0, -8, 35, 0, -6, 46), ("air", 0, -8, 46, 0, -1, 46),
        (rung.format("south"), 0, -8, 35, 0, -1, 35), (rung.format("north"), 0, -8, 46, 0, -1, 46),
    )
    g.tell("clear Dev")
    g.play()
    for name, after in (("up the ladder", 5), ("on the vines", 8), ("in the tunnel", 9)):
        time.sleep(after)
        g.picture(name)
    said = g.finish(120)
    way = [t for t in g.me.ticks() if t.n >= g.first]
    g.note("ticks", way[-1].n - way[0].n)
    g.check("the script says it is done", said == "Ladders: done", said)
    g.check("it went to the other end", max(t.z for t in way) > 55.5, max(t.z for t in way))
    g.check("it came back", math.dist(way[-1][1:4], (0.5, LANE, 0.5)) < 0.7, way[-1][1:4])
    g.check("it was on both towers and in the tunnel", max(t.y for t in way) >= LANE + 8 and min(t.y for t in way) <= LANE - 8)
    g.check("nothing hurt it", min(t.health for t in way) >= 20)
    off, late = misses(g)
    g.note("turns that came a tick late", late)
    g.check("the look-ahead fits the game", not off, off[:5])


@case("live.clutches")
def clutches(g):
    """Jumps from towers of 6, 10, 15 and 20 blocks into the water of his bucket, and is dropped twice while he waits."""
    parts = []
    for i, high in enumerate((6, 10, 15, 20)):
        z = 10 + i * 12
        parts += [("stone", -2, 0, z, 2, high - 1, z + 4), ("ladder[facing=south]", 1, 0, z + 5, 1, high - 1, z + 5)]
    lane(g, *parts)
    g.tell("clear Dev")
    g.give(4, "water_bucket")
    g.give(0, "iron_axe")
    g.play()
    for i, high in enumerate((22, 35)):
        until(lambda: sum("waits for a fall" in line for line in g.lines()) > i, 120, "the script to wait")
        time.sleep(1)
        g.tell(f"tp Dev 3.5 {LANE + high} 2.5")
        time.sleep(1)
    said = g.finish(60)
    way = [t for t in g.me.ticks() if t.n >= g.first]
    g.note("ticks", way[-1].n - way[0].n)
    g.note("health", min(t.health for t in way))
    g.check("the script says it is done", said == "Clutches: done", said)
    g.check("nothing hurt it", min(t.health for t in way) >= 20, min(t.health for t in way))
    g.check("he still has the water", g.bag().get("water_bucket") == 1, g.bag())
    wet = g.saved().find("water", (0, LANE, 25), 40)
    g.check("no water is left where he landed", not wet, wet)


@case("live.divers")
def divers(g):
    """Through a hole in a wall under water and a tunnel of 20 blocks full of water, there and back."""
    lane(
        g, ("water", -5, -8, 6, 5, -1, 24), ("stone", -6, -8, 14, 6, 8, 15), ("water", -3, -6, 14, -3, -5, 15),
        ("water", -1, -6, 32, 1, -1, 36), ("water", 0, -6, 37, 0, -6, 56), ("water", -1, -6, 57, 1, -1, 61), ("stone", -6, 0, 46, 6, 8, 46),
    )
    g.tell("clear Dev")
    g.play()
    for name, after in (("under water", 6), ("in the tunnel", 8)):
        time.sleep(after)
        g.picture(name)
    said = g.finish(120)
    way = [t for t in g.me.ticks() if t.n >= g.first]
    g.note("ticks", way[-1].n - way[0].n)
    g.check("the script says it is done", said == "Divers: done", said)
    g.check("it went to the other end", max(t.z for t in way) > 69.5, max(t.z for t in way))
    g.check("it came back", math.dist(way[-1][1:4], (0.5, LANE, 0.5)) < 0.7, way[-1][1:4])
    g.check("nothing hurt it", min(t.health for t in way) >= 20, min(t.health for t in way))
    off, late = misses(g)
    g.note("turns that came a tick late", late)
    g.check("the look-ahead fits the game", not off, off[:5])
