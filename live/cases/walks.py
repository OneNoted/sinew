import json
import math
import time

from rig import WATER, Tick, case

SPRINT = 3.56
LANE = 151


def lane(g, *parts):
    """Builds a stone lane in the air that runs to the south. A part is a block and its box, counted from the start."""
    g.calm()
    g.tell("gamerule random_tick_speed 0")
    g.hover(g.me, 0.5, LANE + 25, 60.5)
    for box in ("-6 141 -6 6 150 60", "-6 141 61 6 150 126"):
        g.tell(f"fill {box} stone")
    for box in ("-6 151 -6 6 160 60", "-6 151 61 6 160 126"):
        g.tell(f"fill {box} air")
    for block, x0, y0, z0, x1, y1, z1 in parts:
        g.tell(f"fill {x0} {LANE + y0} {z0} {x1} {LANE + y1} {z1} {block}")
    g.hover(g.me, 0.5, LANE + 25, 20.5)
    g.land(g.me, f"tp Dev 0.5 {LANE} 0.5 0 0")


def record(g):
    """Plays the course and keeps what the game did in every tick."""
    g.tell("clear Dev")
    g.play()
    said = g.finish(120)
    way = [t for t in g.me.ticks() if t.n >= g.first]
    lines = [[t.n, t.x, t.y, t.z, t.yaw, t.pitch, t.held, t.flags] for t in way]
    (g.folder / "course.json").write_text(json.dumps(lines))
    g.check("the script says it is done", said.endswith(": done"), said)
    off, late = misses(g)
    g.note("turns that came a tick late", late)
    g.check("the look-ahead fits the game", not off, off[:5])


def misses(g):
    """Ticks in which the look-ahead was wrong. A turn is shared among as many pictures as the last tick had. When there are fewer
    in the next one, a part of the turn comes a tick late. Those ticks are counted apart."""
    off, late, before, frames = [], 0, 0, 0
    for mod, line in list(g.me.entries):
        if mod == "eyes" and line[:1].isdigit():
            before, frames = frames, int(line.split()[12])
        elif "off by" in line and frames < before:
            late += 1
        elif "off by" in line:
            off.append(line)
    return off, late


@case("live.land_course")
def land_course(g):
    """The look-ahead of the body fits the game on a course of steps, slabs, falls, ice and soul sand."""
    lane(
        g,
        ("air", -6, -3, 50, 6, -1, 126), ("stone", -6, 0, 34, 6, 0, 37), ("stone_slab", -6, 0, 42, 6, 0, 44),
        ("ice", -6, -4, 62, 6, -4, 74), ("soul_sand", -6, -4, 78, 6, -4, 84), ("snow[layers=4]", -6, -3, 88, 6, -3, 90),
    )
    record(g)


@case("live.water_course")
def water_course(g):
    """The look-ahead of the body fits the game while it dives, swims, treads water and climbs out."""
    lane(g, ("water", -6, -5, 6, 6, -1, 45), ("water", -6, -1, 50, 6, -1, 57), ("water", -6, -2, 62, 6, -1, 64))
    record(g)


@case("live.flow_course")
def flow_course(g):
    """The look-ahead of the body fits the game in flowing water."""
    lane(g, ("air", -2, -1, 4, 2, -1, 30), ("water", 0, -1, 16, 0, -1, 16), ("air", 2, -2, 22, 2, -2, 26))
    record(g)


def legs(g):
    """Cuts the run at each line that names the next place, and measures every walk."""
    found, start, goal, ticks, answer = [], None, None, [], ""
    for mod, line in list(g.me.entries):
        if mod == "eyes" and line[:1].isdigit():
            ticks.append(Tick(*[float(word) if "." in word or "e" in word else int(word) for word in line.split()]))
        elif line.startswith("no, "):
            answer = line[4:]
        elif line.startswith("goes "):
            if goal and ticks:
                found.append(measure(goal, ticks, answer))
            goal = tuple(map(int, line.split()[2:])) if "nowhere" not in line else None
            ticks, answer = ticks[-1:], ""
    return found


def measure(goal, way, answer):
    """Numbers of one walk. Turning is counted apart on land and in water."""
    land, wet, land_turn, wet_turn, still = 0.0, 0.0, 0.0, 0.0, 0
    for a, b in zip(way, way[1:]):
        far, turn = math.hypot(b.x - a.x, b.z - a.z), abs((b.yaw - a.yaw + 180) % 360 - 180)
        still += far < 0.02
        if b.flags & WATER:
            wet, wet_turn = wet + far, wet_turn + turn
        else:
            land, land_turn = land + far, land_turn + turn
    straight = math.dist((way[0].x, way[0].z), (goal[0] + 0.5, goal[2] + 0.5))
    off = math.dist(way[-1][1:4], (goal[0] + 0.5, goal[1], goal[2] + 0.5))
    ticks = way[-1].n - way[0].n
    return {
        "to": goal, "straight": round(straight), "ticks": ticks, "times the sprint": round(ticks / (straight * SPRINT), 2), "land": round(land), "water": round(wet),
        "degrees on land": round(land_turn / max(land, 1), 1), "degrees in water": round(wet_turn / max(wet, 1), 1), "still": still, "off": round(off, 1),
        "health": min(t.health for t in way), "answer": answer or "there",
    }


@case("live.trek", places=((280, 344), (2792, 1384), (-3159, -15), (1080, -6696), (4137, 162), (-1526, -1527)), seconds=400)
def trek(g):
    """Five walks of 60 to 190 blocks through the wild end with an answer, without harm and without spinning."""
    g.stand()
    g.tell("clear Dev")
    g.play()
    for number in range(4):
        time.sleep(12)
        g.picture(f"way {number + 1}")
    said = g.finish(400)
    found = legs(g)
    g.note("walks", found)
    g.check("the script says it is done", said == "Trek: done", said)
    g.check("every walk has an answer", len(found) == 5, len(found))
    for walk in found:
        g.check(f"it stands at {walk['to']}", walk["off"] <= 2.6 or walk["answer"] != "there", walk)
        g.check(f"nothing hurt it on the way to {walk['to']}", walk["health"] >= 20, walk["health"])
    land, turned = sum(w["land"] for w in found), sum(w["land"] * w["degrees on land"] for w in found)
    g.check("it turns less than 15 degrees a block on land", land and turned / land < 15, round(turned / max(land, 1), 1))
    off, late = misses(g)
    g.note("off", off)
    g.note("turns that came a tick late", late)
