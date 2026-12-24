import json

from rig import case
LANE = 151


def lane(g, *parts):
    """Builds a stone lane in the air that runs to the south. A part is a block and its box, counted from the start."""
    g.calm()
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
    """Ticks in which the look-ahead was wrong. A game with less than two pictures a tick makes some turns a tick late, those are counted apart."""
    off, late, frames = [], 0, 0
    for mod, line in list(g.me.entries):
        if mod == "eyes" and line[:1].isdigit():
            frames = int(line.split()[12])
        elif "off by" in line and frames == 1:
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
