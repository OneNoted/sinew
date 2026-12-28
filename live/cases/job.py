import math
import time

from cases.work import chest_beside, hanging
from rig import Tick, case, held

MINUTES = 15


def pauses(g):
    """Every time he did nothing for a second or longer: the seconds, and what the log says about it."""
    found, still, before, why, since = [], 0, None, "", 0
    for mod, line in list(g.me.entries):
        if mod != "eyes":
            why = line.partition("stands still: ")[2] or why
            continue
        if not line[:1].isdigit():
            continue
        now = Tick(*[float(word) if "." in word or "e" in word else int(word) for word in line.split()])
        if now.n < g.first:
            continue
        idle = before and not held(now) and not now.screen and math.dist(now[1:6], before[1:6]) < 0.02
        if not idle and still:
            if still >= 20:
                found.append((round(still / 20, 1), why))
            still, since = 0, now.n
        why = why if idle or now.n < since + 40 else ""
        still, before = still + 1 if idle else 0, now
    return found


@case("cookbook.woodcutter", places=((300, 300), (-1500, 1200)), single=False, named=True)
def long_job(g):
    """The woodcutter works for fifteen minutes and never stands still without a reason. It only plays when it is named."""
    g.stand()
    g.tell("clear Dev")
    for slot in (0, 1, 2):
        g.give(slot, "iron_axe")
    g.give(8, "bread", 64)
    chest = chest_beside(g)
    g.play()
    for minute in range(MINUTES):
        if g.wait_for("Woodcutter: ", 60):
            break
        if minute % 5 == 4:
            g.picture(f"minute {minute + 1}")
    ended = g.wait_for("Woodcutter: ", 1)
    g.check("it still works at the end", not ended, ended)
    g.me.press("K", "shift")
    g.finish(20)
    way = [t for t in g.me.ticks() if t.n >= g.first]
    stops = pauses(g)
    g.note("rounds", sum("next round" in line or line.startswith("way to within 3") for line in g.lines()))
    g.note("times he did nothing for a second or longer, in seconds", stops)
    g.note("share of ticks without a key, a move or an open chest", round(sum(1 for a, b in zip(way, way[1:]) if not held(b) and not b.screen and math.dist(a[1:6], b[1:6]) < 0.02) / max(len(way), 1), 3))
    g.check("he never stands still for more than two seconds without a reason", all(why for seconds, why in stops if seconds > 2), stops)
    g.check("nothing hurt him", min(t.health for t in way) >= 20, min(t.health for t in way))
    world = g.saved()
    logs = world.items(chest).get("oak_log", 0)
    g.note("logs in the chest", logs)
    g.check("at least sixteen logs a minute are in the chest", logs >= 16 * MINUTES, logs)
    left = hanging(world, tuple(math.floor(part) for part in way[-1][1:4]), 48)
    g.note("logs without support, of the tree he was at", left)
    g.check("nothing hangs in the air but the last tree", all(math.dist(spot, way[-1][1:4]) < 14 for spot in left), left)


COUNTRY = (
    (300, 300), (-1500, 1200), (320, 320), (224, -224), (2592, -544),
    (928, -928), (1184, -960), (188, 220), (-64, -64), (300, 304),
)


@case("cookbook.diamonds", places=COUNTRY, single=False, named=True)
def diamonds(g):
    """From bare hands to three diamonds in untouched country."""
    g.stand()
    x, y, z = map(math.floor, g.where())
    g.tell("clear Dev")
    g.play()
    said = g.finish(1500)
    g.picture("end")
    g.check("the script says it is done", said == "Diamonds: done", said)
    g.check("three diamonds", g.bag().get("diamond", 0) >= 3, g.bag())
    g.note("bag", g.bag())
    g.note("biome", g.saved().biome(x, y, z))
