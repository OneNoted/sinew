import time

from rig import case


def night(g):
    g.flat()
    g.tell("clear Dev", "time set midnight", "difficulty normal",
           "scoreboard objectives add kills totalKillCount",
           "scoreboard players set Dev kills 0")
    g.give(1, "diamond_sword")
    g.give(2, "iron_axe")
    g.give(3, "shield")
    g.give(4, "bread", 3)


def forest_of_one(g):
    """A tree and a chest at night, and a woodcutter who has just begun."""
    night(g)
    g.tell("setblock -3 151 0 chest", "setblock 0 150 6 dirt", "fill 0 151 6 0 154 6 oak_log",
           "fill -2 153 4 2 155 8 oak_leaves keep")
    g.play()
    time.sleep(1)


def result(g, kills):
    said = g.finish(40)
    g.check("the script finished", said.endswith(": done"), said)
    scored = g.ask("scoreboard players get Dev kills", r"Dev has (\d+) ").group(1)
    g.check("the player got the kills", int(scored) == kills, scored)
    health = g.ask("data get entity Dev Health", r"entity data: ([\d.]+)f").group(1)
    g.check("the player lived", float(health) > 0, health)
    g.note("health", health)
    g.check("the shield is in the other hand", g.ask("execute if items entity Dev weapon.offhand shield", "Test (passed|failed)").group(1) == "passed")


def duel(g, kind):
    night(g)
    if kind == "skeleton":
        g.tell("fill -40 150 -40 40 150 40 stone")
    g.tell(f"summon {kind} 0.5 151 9.5")
    g.play()
    result(g, 1)


@case("live.duel")
def zombie(g):
    """Fights a zombie at night."""
    duel(g, "zombie")


@case("live.duel")
def skeleton(g):
    """Gets past a skeleton's bow."""
    duel(g, "skeleton")


@case("live.duel")
def creeper(g):
    """Kills a creeper before it can explode."""
    duel(g, "creeper")


@case("live.night_shift")
def night_shift(g):
    """Three zombies interrupt a woodcutter. He still puts the logs away."""
    forest_of_one(g)
    g.tell(*(f"summon zombie {x} 151 4.5" for x in (6.5, 7.5, 8.5)))
    result(g, 3)
    g.check("four logs in the chest", g.saved().items((-3, 151, 0)).get("oak_log") == 4)


@case("live.night_shift")
def spider(g):
    """A spider comes for a woodcutter at night."""
    forest_of_one(g)
    g.tell("summon spider 6.5 151 4.5")
    result(g, 1)


@case("live.night_shift")
def grudge(g):
    """A zombified piglin stands beside a woodcutter in peace until it gets angry with him."""
    forest_of_one(g)
    g.tell('summon zombified_piglin 4.5 151 2.5 {Tags:["one"]}')
    time.sleep(1.5)
    g.check("he left it alone", g.ask("scoreboard players get Dev kills", r"Dev has (\d+) ").group(1) == "0")
    who = g.ask("data get entity Dev UUID", r"entity data: (\[I; .*?\])").group(1)
    g.tell(f"data merge entity @e[tag=one,limit=1] {{angry_at:{who},anger_end_time:100000000L}}")
    result(g, 1)
