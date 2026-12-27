from rig import case, until


@case("live.errand", single=False, alone=True)
def alone_hurt(g):
    """Gets away from a zombie, eats, heals and finishes the job."""
    g.flat(length=36)
    g.tell("difficulty normal", "time set midnight", "fill -32 150 -32 32 150 32 stone", "clear Dev",
           "effect give Dev hunger 9 200 true")
    g.give(1, "bread", 12)
    until(lambda: g.me.ticks()[-1].food < 17, 8, "hunger")
    g.tell("effect clear Dev")
    g.play()
    g.tell("summon zombie 2.5 151 0.5", "damage Dev 15 minecraft:generic")
    until(lambda: abs(g.where()[0] - 2.5) > 9, 8, "running away")
    g.tell("kill @e[type=zombie]")
    g.check("the script ends", g.finish(36) == "Errand: done", g.lines())
    g.check("he ate", g.bag().get("bread", 0) < 12)
    g.check("he healed and continued", "well enough to go on" in g.lines() and g.lines().count("first line") == 1, g.lines())


def die(g, instant):
    g.flat(length=36)
    g.tell("clear Dev", "spawnpoint Dev 28 151 0", "gamerule keep_inventory false",
           f"gamerule immediate_respawn {str(instant).lower()}")
    g.give(1, "diamond", 3)
    g.play()
    g.tell("kill Dev")
    g.check("he comes back", g.wait_for("back in the world", 10), g.lines())


@case("live.errand", single=False, alone=True)
def alone_death(g):
    """Respawns, collects the diamonds and starts over."""
    die(g, False)
    g.check("he pressed respawn", "pressed respawn" in g.lines(), g.lines())
    g.check("the script ends", g.finish(25) == "Errand: done", g.lines())
    g.check("he has the diamonds", g.bag().get("diamond") == 3 and "diamonds 3" in g.lines())
    g.check("he started over", g.lines().count("first line") == 2, g.lines())


@case("live.errand", single=False, alone=True)
def alone_twice(g):
    """Dies on the way back and leaves the diamonds behind."""
    die(g, True)
    until(lambda: 10 < g.where()[0] < 22, 10, "walking back")
    g.tell("kill Dev")
    g.check("the script ends", g.finish(16) == "Errand: done", g.lines())
    g.check("he gave up the trip", "died on the way back, leaving my things there" in g.lines(), g.lines())
    g.check("he stayed at spawn", g.where()[0] > 26 and "diamond" not in g.bag())
