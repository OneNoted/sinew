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


@case("live.smelt_iron")
def smelt(g):
    """Smelts two ingots from one piece of coal and takes the furnace back."""
    g.flat()
    g.tell("clear Dev", "give Dev raw_iron 3", "give Dev coal 2", "give Dev furnace", "give Dev iron_pickaxe")
    g.play()
    said = g.finish(50)
    g.check("smelted", said == "Smelt iron: done", said)
    bag = g.bag()
    g.check("the furnace and the change came back", bag == {"iron_ingot": 2, "raw_iron": 1, "coal": 1, "furnace": 1, "iron_pickaxe": 1}, bag)


@case("live.smelt_iron")
def make_furnace(g):
    """Makes a furnace at a table and feeds it planks as the fire goes out."""
    g.flat()
    g.tell("clear Dev", "setblock 3 151 0 crafting_table", "give Dev cobblestone 8",
           "give Dev raw_iron 3", "give Dev oak_planks 4", "give Dev iron_pickaxe")
    g.play()
    said = g.finish(50)
    g.check("smelted", said == "Smelt iron: done", said)
    bag = g.bag()
    g.check("two planks burned and the furnace came back", bag == {"iron_ingot": 2, "raw_iron": 1, "oak_planks": 2, "furnace": 1, "iron_pickaxe": 1}, bag)
    g.check("the table is still there", g.ask("execute if block 3 151 0 crafting_table", "Test (passed|failed)").group(1) == "passed")
