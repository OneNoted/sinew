import math

from rig import case


def check_block(g, spot, name):
    coords = " ".join(map(str, spot))
    result = g.ask(f"execute if block {coords} {name}", r"Test (passed|failed)")
    g.check(f"{name} at {coords}", result.group(1) == "passed", result.group(0))


def finish(g, home, done, left=0, seconds=100):
    g.play()
    end = g.finish(seconds)
    g.check("finished", end == "Clearing: done", end)
    reports = [line for line in g.lines() if "area report" in line]
    g.check("the counts match", any(f"{done} done {left} left 0 unseen" in line for line in reports), reports)
    pos = g.where()
    g.check("walked back", math.dist(pos, home) < 0.85, pos)
    return g.bag()


@case("live.clearing", single=False)
def fell_forest(g):
    """Clear twenty trees, leaving both houses intact."""
    y = g.flat(floor="grass_block")
    g.tell("clear Dev", f"fill -12 {y - 1} 15 12 {y - 1} 20 grass_block", "gamerule random_tick_speed 0")
    g.give(0, "netherite_axe[enchantments={efficiency:5}]")
    trees = [(x, z) for z in range(3, 16, 4) for x in range(-8, 9, 4)]
    for x, z in trees:
        g.tell(f"fill {x-1} {y+2} {z-1} {x+1} {y+4} {z+1} oak_leaves[persistent=false,distance=1]",
               f"fill {x} {y} {z} {x} {y+3} {z} oak_log")
    houses = []
    for side in (-1, 1):
        for x in (10 * side, 11 * side, 12 * side):
            for h in range(4):
                for z in range(5, 10):
                    if h == 3 or x != 11 * side or z in (5, 9):
                        name = "oak_log" if h < 3 and z in (5, 9) and x != 11 * side else "oak_planks"
                        houses.append(((x, y + h, z), name))
                        g.tell(f"setblock {x} {y+h} {z} {name}")
    bag = finish(g, (0.5, y, 0.5), 20, seconds=145)
    g.check("all logs in the bag", bag.get("oak_log") == 80, bag)
    for x, z in trees:
        for h in range(4):
            check_block(g, (x, y+h, z), "air")
    for spot, name in houses:
        check_block(g, spot, name)


def deep(g, ores):
    g.calm()
    g.hover(g.me, 0.5, -32, 0.5)
    g.tell("clear Dev", "fill 0 -32 0 0 -31 1 air")
    for x, y, z in ores:
        source = g.ask(f"execute if block {x} {y} {z} deepslate", r"Test (passed|failed)")
        if source.group(1) == "failed":
            check_block(g, (x, y, z), "tuff")
        g.tell(f"setblock {x} {y} {z} deepslate_diamond_ore")
    g.land(g.me, "tp Dev 0.5 -32 0.5 0 0")
    g.give(0, "netherite_pickaxe[enchantments={efficiency:5}]")


def mined(g, ores, diamonds):
    bag = finish(g, (0.5, -32, 0.5), len(ores))
    g.check("diamonds in the bag", bag.get("diamond") == diamonds, bag)
    for spot in ores:
        check_block(g, spot, "air")
    return bag


@case("live.clearing", single=False)
def diamonds(g):
    """Mine five veins in deep ground beside lava and below gravel."""
    ores = [(1, -33, 1), (1, -32, 1), (0, -32, 4), (0, -31, 4), (1, -32, 4),
            (-1, -32, 7), (0, -32, 7), (0, -32, 10), (1, -32, 10), (1, -31, 10),
            (0, -32, 13), (0, -31, 13)]
    deep(g, ores)
    g.tell("setblock 0 -33 1 lava", "setblock -1 -31 7 gravel")
    g.give(1, "dirt", 4)
    mined(g, ores, 12)
    check_block(g, (0, -33, 1), "dirt")


@case("live.clearing", single=False)
def protected_vein(g):
    """Leave a vein against a chest untouched."""
    ores = [(0, -32, 4), (0, -31, 4)]
    deep(g, ores)
    g.tell("setblock 1 -32 4 chest", "setblock 1 -31 4 oak_planks")
    bag = finish(g, (0.5, -32, 0.5), 0, len(ores))
    g.check("no diamond taken", not bag.get("diamond"), bag)
    for p in ores:
        check_block(g, p, "deepslate_diamond_ore")
    check_block(g, (1, -32, 4), "chest")
    check_block(g, (1, -31, 4), "oak_planks")


@case("live.clearing", single=False)
def mine_store(g):
    """Carry a full stack to the chest and go on through the tunnel."""
    ores = [(0, -32, 3), (0, -32, 8)]
    deep(g, ores)
    g.tell("fill -2 -32 0 -1 -31 0 air", "setblock -2 -32 0 chest")
    for i in range(27):
        g.tell(f"item replace entity Dev inventory.{i} with dirt 64")
    for i in range(1, 6):
        g.give(i, "dirt", 64)
    g.give(6, "tuff", 1)
    g.give(7, "cobbled_deepslate", 1)
    g.give(8, "diamond", 63)
    mined(g, ores, 1)
    text = g.ask("data get block -2 -32 0 Items", r"block data: (\[.*\])").group(1)
    g.check("all 64 diamonds stored", "minecraft:diamond" in text and "count: 64" in text, text)


@case("live.clearing", single=False)
def pick_breaks(g):
    """Use a second pick when the first one breaks."""
    ores = [(0, -32, 2), (0, -32, 5)]
    deep(g, ores)
    g.give(0, "iron_pickaxe[damage=249]")
    g.tell("item replace entity Dev inventory.0 with iron_pickaxe[damage=243]")
    bag = mined(g, ores, 2)
    g.check("one pick broke", bag.get("iron_pickaxe") == 1, bag)
