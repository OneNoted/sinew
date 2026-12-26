from rig import case


@case("live.make_pick")
def pickaxe(g):
    """Makes a pickaxe and takes back the table, starting with just three logs."""
    g.flat()
    g.tell("clear Dev", "give Dev oak_log 3")
    g.play()
    said = g.finish(35)
    g.check("crafted", said == "Make pick: done", said)
    bag = g.bag()
    g.check("the pickaxe, table and change are in the bag", bag == {"wooden_pickaxe": 1, "crafting_table": 1, "oak_planks": 3, "stick": 2}, bag)


@case("live.make_pick")
def iron_pick(g):
    """Uses the table beside the player."""
    g.flat()
    g.tell("clear Dev", "setblock 3 151 0 crafting_table", "give Dev stick 2", "give Dev iron_ingot 3")
    g.play()
    said = g.finish(25)
    g.check("crafted", said == "Make pick: done", said)
    bag = g.bag()
    g.check("one iron pickaxe", bag == {"iron_pickaxe": 1}, bag)
    g.check("the table is still there", g.ask("execute if block 3 151 0 crafting_table", "Test (passed|failed)").group(1) == "passed")


@case("live.make_pick")
def missing_iron(g):
    """Reports the shortage and leaves the sticks in the bag."""
    g.flat()
    g.tell("clear Dev", "setblock 3 151 0 crafting_table", "recipe give Dev minecraft:iron_pickaxe", "give Dev stick 2")
    g.play()
    said = g.finish(20)
    g.check("three ingots short", said == "Make pick: gave up, 3 iron_ingot are missing for iron_pickaxe", said)
    bag = g.bag()
    g.check("nothing spent", bag == {"stick": 2}, bag)
