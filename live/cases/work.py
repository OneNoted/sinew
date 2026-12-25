import math
import re
import time

from rig import case

NATURAL = ("air", "cave_air", "water", "_leaves", "_log", "grass", "fern", "snow", "vine", "bush", "flower", "mushroom", "sapling", "leaf_litter")
FORESTS = ((300, 300), (-1500, 1200))
WOODS = {(1200, -1500): "birch_log", (224, -224): "spruce_log", (496, -1628): "spruce_log", (80, -496): "spruce_log", (2700, 1200): "acacia_log", (1200, -950): "acacia_log"}


def hanging(world, middle, reach=20):
    """Logs that no chain of logs connects to the ground."""
    logs = set(world.find("_log", middle, reach + 12))
    seen = [spot for spot in logs if not world.block(spot[0], spot[1] - 1, spot[2]).endswith(NATURAL)]
    held = set(seen)
    while seen:
        x, y, z = seen.pop()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    spot = (x + dx, y + dy, z + dz)
                    if spot in logs and spot not in held:
                        held.add(spot)
                        seen.append(spot)
    return sorted(spot for spot in logs - held if max(abs(spot[0] - middle[0]), abs(spot[2] - middle[2])) <= reach)


def chest_beside(g):
    """Puts a chest on the ground near the player, where it can be opened."""
    x, y, z = (math.floor(part + 0.01) for part in g.where())
    for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2), (2, 2), (-2, -2), (3, 0), (-3, 0), (0, 3), (0, -3)):
        spot = (x + dx, y, z + dz)
        tests = (f"{spot[0]} {y - 1} {spot[2]} air", f"{spot[0]} {y} {spot[2]} air", f"{spot[0]} {y + 1} {spot[2]} air")
        if [g.ask(f"execute if block {test}", r"Test (passed|failed)").group(1) for test in tests] == ["failed", "passed", "passed"]:
            break
    g.tell("setblock {} {} {} chest".format(*spot))
    return spot


def cut_wood(g, name, kind):
    g.stand()
    g.tell("clear Dev")
    g.give(2, "iron_axe")
    g.give(8, "bread", 16)
    chest = chest_beside(g)
    g.play()
    time.sleep(8)
    g.picture("middle")
    said = g.finish(240)
    g.picture("end")
    g.check("the script says it is done", said == f"{name}: done", said)
    world = g.saved()
    found = world.items(chest)
    kind = kind or max(found, key=found.get, default="log")
    g.check(f"at least 16 {kind} in the chest of the saved world", found.get(kind, 0) >= 16, found)
    left = hanging(world, chest)
    g.check("no log without support is left", not left, left)
    g.note("chest", found)


@case("lumberjack", places=FORESTS)
def oak(g):
    """The three line script in oak forests: 16 logs in the chest and nothing left in the air."""
    cut_wood(g, "Lumberjack", "oak_log")


@case("live.wood", places=tuple(WOODS))
def wood(g):
    """The same with the wood that grows there: birch, spruce and acacia, and spruce beside a village."""
    cut_wood(g, "Wood", WOODS.get(tuple(g.place)))


class Chores:
    """Small jobs one after the other on one platform. A coloured block beside the player says which one."""

    flag, name = "wool", "Chore"

    def __init__(self, g):
        self.g = g
        g.flat()

    def ask(self, colour, *commands):
        """Clears the platform, runs commands, starts the script and answers its last line."""
        g = self.g
        g.tell("fill -12 151 -12 24 166 14 air", "fill -12 150 -12 24 150 14 stone", "kill @e[type=item]", "clear Dev")
        g.tell("tp Dev 0.5 151 0.5 0 0", f"setblock 0 151 -1 {colour}_{self.flag}", *commands)
        time.sleep(2.5)
        before = len(g.lines())
        g.me.press("K")
        end = time.time() + 60
        while time.time() < end:
            done = [line for line in g.lines()[before:] if line.startswith(f"{self.name}: ")]
            if done:
                return done[-1]
            time.sleep(0.2)
        return "no end"

    def expect(self, what, said, pattern):
        self.g.check(what, re.fullmatch(f"{self.name}: {pattern}", said), said)

    def box(self, x, y, z):
        """What a box holds as the server knows it."""
        text = self.g.ask(f"data get block {x} {y} {z} Items", rf"{x}, {y}, {z} has the following block data: (\[.*\])|Found no elements").group(1) or ""
        found = {}
        for one in re.split(r"(?=\{)", text):
            name, number = re.search(r'id: "minecraft:(\w+)"', one), re.search(r"count: (\d+)", one)
            if name:
                found[name.group(1)] = found.get(name.group(1), 0) + (int(number.group(1)) if number else 1)
        return found

    def is_there(self, x, y, z, block):
        return self.g.ask(f"execute if block {x} {y} {z} {block}", r"Test (passed|failed)").group(1) == "passed"


def full(at, item="stone", slots=27):
    return [f"item replace block {at} container.{i} with {item} 64" for i in range(slots)]


@case("live.chore", seconds=900)
def failures(g):
    """Every way to fail ends with a true sentence."""
    c = Chores(g)
    c.expect("bedrock", c.ask("white", "setblock 3 151 2 bedrock"), "gave up, bedrock at 3 151 2 cannot be broken")
    c.expect("no chest", c.ask("magenta", "give Dev dirt 10"), "gave up, no chest within 48 blocks")
    c.expect("full chest", c.ask("magenta", "give Dev dirt 10", "setblock 3 151 0 chest", *full("3 151 0")), "gave up, no room for 7 dirt in the chests around")
    c.expect("covered chest", c.ask("magenta", "give Dev dirt 10", "setblock 3 151 0 chest", "setblock 3 152 0 stone"), "gave up, chest at 3 151 0 does not open, stone is on top")
    c.expect("full bag", c.ask("light_blue", "setblock 0 150 5 dirt", "setblock 0 151 5 oak_log", *[f"item replace entity Dev {'hotbar' if i < 9 else 'inventory'}.{i % 9 if i < 9 else i - 9} with dirt 64" for i in range(36)]), "gave up, the bag is full, I have 0 of 4 oak_log")
    c.expect("no tool", c.ask("yellow", "setblock 3 151 2 iron_ore"), "gave up, iron_ore gives nothing without a stone_pickaxe or a better one")
    c.expect("lost drop", c.ask("light_blue", "give Dev iron_axe", "fill 23 150 -12 24 150 14 air", "setblock 23 151 0 oak_log"), r"gave up, no oak_log within 32 blocks.*")
    c.expect("no block to put it against", c.ask("light_gray", "give Dev dirt 2", "fill 2 150 -1 4 150 1 air"), "gave up, nothing to put it against at 3 151 0")
    c.expect("iron door", c.ask("cyan", "setblock 3 151 0 iron_door[half=lower]", "setblock 3 152 0 iron_door[half=upper]"), "gave up, iron_door at 3 15[12] 0 does not react")


@case("live.chore", seconds=400, single=False, more="spawn-protection=6")
def protected(g):
    """A server that forbids digging and building near the spawn puts everything back, and the script says so."""
    c = Chores(g)
    g.tell("op Somebody", "setworldspawn 0 151 0")
    c.expect("the server puts a block back", c.ask("orange", "setblock 3 151 2 dirt"), "gave up, the server put dirt at 3 151 2 back")
    g.check("the dirt is still there", c.is_there(3, 151, 2, "dirt"))
    c.expect("the server takes a placed block away", c.ask("light_gray", "give Dev dirt 2"), "gave up, the server .*3 151 0.*")
    g.check("nothing was placed", c.is_there(3, 151, 0, "air"))


@case("live.chore", seconds=300, blurs=True)
def no_focus(g):
    """Digging does nothing while the window is in the background, and the script says so."""
    c = Chores(g)
    g.me.blur()
    c.expect("no focus", c.ask("orange", "setblock 3 151 2 dirt"), "gave up, digging does nothing, click into the game window")


@case("live.chore", seconds=900)
def boxes(g):
    """Stores into a chest, a double chest and a barrel, goes on to the next box when one is full, and takes out exactly what is asked for."""
    c = Chores(g)
    c.expect("one chest, some stay in the bag", c.ask("magenta", "give Dev dirt 100", "setblock 3 151 0 chest"), "done")
    g.check("97 dirt in the chest and 3 in the bag", (c.box(3, 151, 0), g.bag()) == ({"dirt": 97}, {"dirt": 3}), (c.box(3, 151, 0), g.bag()))
    double = ("setblock 3 151 0 chest[facing=west,type=right]", "setblock 3 151 1 chest[facing=west,type=left]")
    c.expect("double chest with one free slot, then a barrel", c.ask("magenta", "give Dev dirt 131", *double, *full("3 151 0"), *full("3 151 1", slots=26), "setblock -5 151 2 barrel"), "done")
    seen = (c.box(3, 151, 0).get("dirt", 0) + c.box(3, 151, 1).get("dirt", 0), c.box(-5, 151, 2).get("dirt", 0), g.bag().get("dirt", 0))
    g.check("64 in the double chest, 64 in the barrel, 3 in the bag", seen == (64, 64, 3), seen)
    c.expect("take 5 of 64", c.ask("lime", "setblock 3 151 0 barrel", "item replace block 3 151 0 container.4 with bread 64"), "done")
    g.check("5 bread in the bag and 59 in the barrel", (g.bag(), c.box(3, 151, 0)) == ({"bread": 5}, {"bread": 59}), (g.bag(), c.box(3, 151, 0)))
    c.expect("take from two boxes, too few", c.ask("lime", "setblock 3 151 0 barrel", "item replace block 3 151 0 container.4 with bread 2", "setblock -4 151 0 chest", "item replace block -4 151 0 container.1 with bread 1"), "gave up, 2 bread are missing, there are no more in the chests around")
    g.check("3 bread in the bag", g.bag() == {"bread": 3}, g.bag())


@case("live.chore", seconds=900)
def build(g):
    """Places on the ground, on a block, a torch and under the own feet, and clean_up takes it all back."""
    c = Chores(g)
    before = len(g.lines())
    c.expect("place and clean up", c.ask("gray", "give Dev dirt 16", "give Dev torch 4", "give Dev iron_shovel"), "done")
    g.check("it was built", "built" in g.lines()[before:], g.lines()[before:])
    empty = [c.is_there(*spot, "air") for spot in ((3, 151, 0), (3, 152, 0), (3, 153, 0), (2, 151, 0), (0, 151, 0), (0, 152, 0), (0, 153, 0))]
    g.check("nothing is left", all(empty), empty)
    bag = g.bag()
    g.check("everything is in the bag again", (bag.get("dirt"), bag.get("torch")) == (16, 4), bag)


@case("live.chore", seconds=900)
def tall(g):
    """A trunk of twelve logs is cut from own blocks that are taken back, and the logs in a wall stay where they are."""
    c = Chores(g)
    before = len(g.lines())
    c.expect("a tall tree", c.ask("light_blue", "give Dev iron_axe", "setblock 5 150 0 dirt", "fill 5 151 0 5 162 0 oak_log", "fill 4 159 -1 6 163 1 oak_leaves keep"), "done")
    g.check("it went up", any("goes up" in line for line in g.lines()[before:]), g.lines()[before:])
    left = [spot for spot in ((x, y, z) for x in range(4, 7) for y in range(151, 163) for z in (-1, 0, 1)) if c.is_there(*spot, "oak_log")]
    g.check("no log is left", not left, left)
    g.check("all twelve are in the bag", g.bag().get("oak_log") == 12, g.bag())
    c.expect("the wall of a house", c.ask("light_blue", "give Dev iron_axe", "fill 3 151 2 7 153 2 oak_log", "setblock 5 154 2 oak_planks"), "gave up, every oak_log within 32 blocks may be part of a build")


@case("live.chore", seconds=900)
def hands(g):
    """Takes a tool from deep in the bag, opens a door and lies down in a bed."""
    c = Chores(g)
    c.expect("equip", c.ask("pink", "give Dev dirt 3", "item replace entity Dev inventory.12 with iron_axe"), "done")
    held = g.ask("data get entity Dev SelectedItem", r"entity data: (\{.*\})").group(1)
    g.check("the axe is in the hand", "iron_axe" in held, held)
    c.expect("door", c.ask("cyan", "setblock 3 151 0 oak_door[half=lower]", "setblock 3 152 0 oak_door[half=upper]"), "done")
    g.check("the door is open", c.is_there(3, 151, 0, "oak_door[open=true]"))
    c.expect("lever on the ground", c.ask("blue", "setblock 3 151 0 lever[face=floor,facing=north]"), "done")
    g.check("the lever is on", c.is_there(3, 151, 0, "lever[powered=true]"))
    c.expect("lever on a wall", c.ask("blue", "setblock 4 152 0 stone", "setblock 3 152 0 lever[face=wall,facing=west]"), "done")
    g.check("the lever on the wall is on", c.is_there(3, 152, 0, "lever[powered=true]"))
    bed = ("setblock 3 151 1 red_bed[part=foot,facing=south]", "setblock 3 151 2 red_bed[part=head,facing=south]")
    c.expect("bed by day", c.ask("purple", *bed), "gave up, red_bed at 3 151 [12] does not react.*")
    c.expect("bed at night", c.ask("purple", *bed, "gamerule advance_time true", "time set midnight"), "done")
    g.tell("gamerule advance_time false", "time set day")
