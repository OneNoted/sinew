import math
import time

from cases.work import Chores, chest_beside
from rig import case, held


class Odd(Chores):
    flag, name = "terracotta", "Odd job"


@case("live.odd_job", seconds=900)
def odd_jobs(g):
    """Two chests one after the other and then a walk, stacks of sixteen, a stone hut with logs in it, the nearest player, falling gravel, a floor of slabs and an alarm that stays true."""
    c = Odd(g)
    c.expect("both chests are opened, and the last one is closed for the walk", c.ask("orange", "setblock 3 151 0 chest", "setblock 3 151 6 chest"), "done")
    c.expect("20 pearls with 16 in the bag", c.ask("magenta", "setblock 3 151 0 barrel", "item replace block 3 151 0 container.4 with ender_pearl 16", "item replace entity Dev hotbar.0 with ender_pearl 16"), "done")
    seen = (g.bag().get("ender_pearl"), c.box(3, 151, 0).get("ender_pearl"))
    g.check("20 are in the bag and 12 in the barrel", seen == (20, 12), seen)
    corners = [(x, z) for x in (3, 7) for z in (3, 7)]
    hut = ["fill 3 151 3 7 153 7 stone hollow", *(f"fill {x} 152 {z} {x} 153 {z} oak_log" for x, z in corners)]
    c.expect("a stone hut with pillars of logs", c.ask("light_blue", "give Dev iron_axe", *hut), "gave up, every oak_log within 32 blocks may be part of a build")
    g.check("the pillars stand", all(c.is_there(x, y, z, "oak_log") for x, z in corners for y in (152, 153)))
    c.expect("nobody else is there", c.ask("yellow"), "gave up, no player within 32 blocks")
    before = len(g.lines())
    c.expect("the lowest of five blocks of gravel", c.ask("lime", "give Dev iron_shovel", "fill 0 151 3 0 155 3 gravel"), "done")
    time.sleep(2)
    g.check("the way is free", "there is air" in g.lines()[before:] and c.is_there(0, 151, 3, "air"), g.lines()[before:])
    c.expect("a block between slabs and under another one", c.ask("pink", "fill -12 151 1 12 151 10 smooth_stone_slab", "give Dev dirt 4", "setblock 3 152 0 stone"), "done")
    g.tell("difficulty easy", "effect give Dev hunger 9 120 true")
    time.sleep(10)
    g.tell("effect clear Dev")
    before = len(g.lines())
    c.expect("an alarm that stays true", c.ask("gray", "damage Dev 12"), "done")
    lines = g.lines()[before:]
    g.check("he was hurt all the time", g.me.ticks()[-1].health < 10, g.me.ticks()[-1].health)
    g.check("the log says it once", sum("breaks in: low health" in line for line in lines) == 1 and len(lines) < 60, lines[:20])


@case("live.odd_job", seconds=300, wide=True)
def own_screens(g):
    """K belongs to the bag, to the name in an anvil and to the chat while they are open. Whoever opens a screen in a walk has control."""
    c = Odd(g)
    g.tell("fill -12 151 -12 24 166 14 air", "setblock 0 151 -1 white_terracotta", "setblock 2 151 0 anvil", "clear Dev", "give Dev dirt 3")

    def silent(what):
        time.sleep(1)
        before = len(g.lines())
        g.picture(what)
        g.me.press("K")
        time.sleep(1.5)
        g.check(f"K starts nothing in {what}", not g.lines()[before:], g.lines()[before:])
        g.me.press("Escape")
        time.sleep(1)

    g.me.press("E")
    silent("the bag")
    g.me.press("T")
    silent("the chat")
    g.tell("tp Dev 0.5 151 0.5 -90 40")
    time.sleep(1)
    g.me.press("R")
    silent("an anvil")
    g.tell("setblock 2 151 0 air", "tp Dev 0.5 151 0.5 0 0")
    time.sleep(1)
    for name, key in (("the menu", "Escape"), ("the chat", "T"), ("the bag", "E")):
        before = len(g.lines())
        g.me.press("K")
        time.sleep(0.9)
        g.check(f"he walks before {name}", "forward" in held(g.me.ticks()[-1]), g.lines()[before:])
        g.me.press(key)
        time.sleep(1)
        g.me.press("Escape")
        time.sleep(1.5)
        g.check(f"{name} gives control", g.lines()[-1:] == ["Odd job paused: you have control"], g.lines()[before:])
        g.check(f"nothing is held after {name}", not any(held(t) for t in g.me.ticks()[-15:]))
        g.me.press("K", "shift")
        time.sleep(0.5)
        g.tell("tp Dev 0.5 151 0.5 0 0")
        time.sleep(0.5)


@case("live.mast", seconds=300)
def interrupted_mast(g):
    """The player takes over again and again while the script goes up on dirt. In the end nothing is left in the air."""
    g.flat()
    g.tell("clear Dev")
    g.give(0, "dirt", 32)
    time.sleep(1)
    g.play()
    for wait in (1.6, 0.9, 1.0, 1.1, 1.2, 0.95, 1.05, 1.15, 1.25, 1.0):
        time.sleep(wait)
        g.me.hold("ShiftLeft", True)
        time.sleep(0.7)
        g.me.hold("ShiftLeft", False)
        time.sleep(0.3)
        g.me.press("K")
    said = g.finish(120)
    time.sleep(1)
    left = [y for y in range(151, 168) if g.ask(f"execute if block 0 {y} 0 dirt", r"Test (passed|failed)").group(1) == "passed"]
    g.check("the script says it is done", said == "Mast: done", said)
    g.check("he was taken over ten times", sum("you have control" in line for line in g.lines()) == 10)
    g.check("no dirt is left", not left, left)
    g.check("all dirt is in the bag", g.bag().get("dirt") == 32, g.bag())


@case("lumberjack", places=((-1500, 1200),))
def last_bread(g):
    """The last bread does not fill him, and the job goes on."""
    g.stand()
    g.tell("clear Dev")
    g.give(2, "iron_axe")
    g.give(8, "bread", 1)
    chest_beside(g)
    g.tell("difficulty easy", "effect give Dev hunger 20 120 true")
    time.sleep(12)
    g.tell("effect clear Dev")
    g.play()
    said = g.finish(200)
    g.check("he ate", any("breaks in: a meal" in line for line in g.lines()), g.lines())
    g.check("the script says it is done", said == "Lumberjack: done", said)


@case("lumberjack", places=((-1500, 1200),))
def quick_death(g):
    """The player dies in the middle of the job on a server that lets the dead come back at once."""
    g.stand()
    g.tell("clear Dev", "gamerule immediate_respawn true")
    g.give(2, "iron_axe")
    g.play()
    end = time.time() + 40
    while time.time() < end and "attack" not in held(g.me.ticks()[-1]):
        time.sleep(0.05)
    g.tell("kill Dev")
    time.sleep(4)
    g.check("he says that he died", g.lines()[-1:] == ["Lumberjack: you died"], g.lines()[-4:])
    g.check("no key is held", not any(held(t) for t in g.me.ticks()[-20:]), [held(t) for t in g.me.ticks()[-5:]])


@case("cookbook.light_the_way", places=((300, 300), (200, 830)))
def light_the_way(g):
    """Four torches on natural ground, each at a place whose height the script does not know. Where one does not fit the log says why."""
    g.stand()
    g.tell("clear Dev")
    g.give(4, "torch", 9)
    g.play()
    said = g.finish(120)
    g.picture("end")
    g.check("the script says it is done", said == "Light the way: done", said)
    x, y, z = (math.floor(part) for part in g.where())
    lit = [spot for spot in g.saved().find("torch", (x + 16, y, z), 28)]
    unlit = [line for line in g.lines() if "no torch here" in line]
    g.check("each of the four places has a torch or a reason", len(lit) + len(unlit) == 4 and len(lit) >= 2, (lit, unlit))
