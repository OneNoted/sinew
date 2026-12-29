import re
import time

from rig import case

MENDING = '{buy:{id:"emerald",count:1},sell:{id:"enchanted_book",count:1,components:{"minecraft:stored_enchantments":{"%s":1}}},maxUses:12}'


def offers(*recipes):
    return "Offers:{Recipes:[" + ",".join(recipes) + "]}"


def villager(x, z, job, *recipes):
    return f'summon villager {x} 151 {z} {{NoAI:1b,Silent:1b,VillagerData:{{profession:"{job}",level:5,type:"plains"}},{offers(*recipes)}}}'


def pool(g):
    g.flat()
    g.tell("fill -4 148 1 9 150 41 stone", "fill -4 151 1 9 154 41 air", "fill -1 149 3 5 149 37 water", "fill -1 150 3 5 150 37 water")


@case("live.market", light=True)
def trade(g):
    """Sells wheat, buys bread and finds the one book with mending among three villagers."""
    g.flat()
    g.tell("clear Dev",
           villager(4.5, 4.5, "farmer", '{buy:{id:"wheat",count:20},sell:{id:"emerald",count:1},maxUses:16}', '{buy:{id:"emerald",count:1},sell:{id:"bread",count:6},maxUses:1}'),
           villager(-4.5, 6.5, "farmer", '{buy:{id:"emerald",count:1},sell:{id:"bread",count:6},maxUses:16}'),
           villager(0.5, 9.5, "librarian", MENDING % "sharpness", MENDING % "mending"))
    g.give(0, "wheat", 64)
    g.give(1, "wheat", 64)
    g.play()
    said = g.finish(90)
    g.check("the script finished", said.endswith(": done"), said)
    bag = g.bag()
    g.check("he sold just enough wheat", bag.get("wheat") == 128 - 60, bag)
    g.check("he has the bread, the book and no emerald left", bag.get("bread") == 12 and bag.get("enchanted_book") == 1 and "emerald" not in bag, bag)
    g.check("the book mends", "mending" in g.ask("data get entity Dev Inventory", r"entity data: (\[.*\])").group(1))
    g.check("he says that nobody sells diamonds", any("nobody here sells diamond" in line for line in g.chat()), g.chat())


@case("live.wizard", light=True)
def enchant(g):
    """Enchants a sword and a book and says why the axe has to wait."""
    g.flat()
    g.tell("clear Dev", "setblock 0 151 5 enchanting_table", "fill -2 151 7 2 152 7 bookshelf", "fill -2 151 3 -2 152 7 bookshelf", "fill 2 151 3 2 152 7 bookshelf", "xp set Dev 31 levels")
    for slot, (item, number) in enumerate({"diamond_sword": 1, "book": 3, "iron_axe": 1, "lapis_lazuli": 4}.items()):
        g.give(slot, item, number)
    g.play()
    said = g.finish(60)
    g.check("the script finished", said.endswith(": done"), said)
    bag, raw = g.bag(), g.ask("data get entity Dev Inventory", r"entity data: (\[.*\])").group(1)
    g.check("the sword is enchanted", re.search(r'"minecraft:enchantments": \{[^}]+\}\}, count: 1, Slot: \S+ id: "minecraft:diamond_sword"', raw), raw[-600:])
    g.check("one book too, and nothing got lost", bag.get("enchanted_book") == 1 and bag.get("book") == 2 and bag.get("iron_axe") == 1 and "lapis_lazuli" not in bag, bag)
    g.check("he says why the axe has to wait", [line.split(",")[0] for line in g.chat()] == ["no offer needs 31 levels", "no lapis_lazuli in the bag"], g.chat())


@case("live.sailor", light=True)
def boat(g):
    """Rows a boat along a pool, gets off and walks on."""
    pool(g)
    g.tell("clear Dev", "summon oak_boat 2.5 151 4.5")
    time.sleep(1)
    g.play()
    said = g.finish(60)
    g.check("the script finished", said.endswith(": done"), said)
    x, y, z = g.where()
    g.check("he walked ashore", abs(x - 8.5) < 1 and abs(z - 30.5) < 1 and y == 151, (x, y, z))
    where = g.ask("data get entity @e[type=oak_boat,limit=1] Pos", r"entity data: \[(\S+)d, (\S+)d, (\S+)d\]").groups()
    g.check("the boat is there too", abs(float(where[2]) - 30) < 6, where)


@case("live.rider")
def horse(g):
    """Rides a horse, stops it before a cliff and goes on foot."""
    g.flat(length=40)
    g.tell("clear Dev", 'summon horse 3.5 151 4.5 {Tame:1b,equipment:{saddle:{id:"saddle",count:1}}}')
    time.sleep(1)
    g.play()
    said = g.finish(60)
    g.check("the script finished", said.endswith(": done"), said)
    g.check("he rode there", "rode there" in g.chat(), g.chat())
    g.check("he stopped at the cliff", any("a deep drop is ahead" in line for line in g.chat()), g.chat())
    x, y, z = g.where()
    g.check("he walked back", abs(x - 20.5) < 1 and abs(z - 0.5) < 1, (x, y, z))


@case("live.household", light=True)
def chores(g):
    """Dresses, throws things away, shears a sheep and sleeps until morning."""
    g.flat()
    g.tell("clear Dev", "setblock 4 151 5 red_bed[part=foot,facing=south]", "setblock 4 151 6 red_bed[part=head,facing=south]", "summon sheep -3.5 151 5.5 {NoAI:1b,Color:0b}", "summon cow 7.5 151 7.5 {NoAI:1b}", "gamerule advance_time true", "time set 13000")
    for slot, (item, number) in enumerate({"dirt": 30, "gravel": 64, "shears": 1, "bucket": 1}.items()):
        g.give(slot, item, number)
    g.tell("item replace entity Dev inventory.3 with iron_chestplate", "item replace entity Dev inventory.4 with shield")
    g.play()
    said = g.finish(90)
    g.check("the script finished", said.endswith(": done"), said)
    g.check("the armour is on", g.passes("if items entity Dev armor.chest iron_chestplate") and g.passes("if items entity Dev weapon.offhand shield"))
    bag = g.bag()
    g.check("twenty dirt are left and no gravel", bag.get("dirt") == 20 and "gravel" not in bag, bag)
    g.check("the sheep is shorn", "1b" in g.ask("data get entity @e[type=sheep,limit=1] Sheared", r"entity data: (\S+)").group(1))
    g.check("the last thing he did was to milk the cow", bag.get("milk_bucket") == 1, bag)
    g.check("he said good morning", "good morning" in g.chat(), g.chat())


@case("live.angler", light=True)
def fishing(g):
    """Catches three things."""
    pool(g)
    g.tell("clear Dev", "give Dev fishing_rod[enchantments={lure:3}]", "scoreboard objectives add caught minecraft.custom:minecraft.fish_caught")
    g.play()
    said = g.finish(120)
    g.check("the script finished", said.endswith(": done"), said)
    g.check("the game counts three catches", g.ask("scoreboard players get Dev caught", r"Dev has (\d+) ").group(1) == "3")


@case("live.traveller", light=True)
def nether(g):
    """Goes to the nether in the middle of a script, and digs, walks and builds there."""
    g.flat()
    g.tell("clear Dev")
    g.give(0, "iron_pickaxe")
    there = "execute in the_nether run"
    g.tell(f"{there} forceload add -16 -16 16 16")
    time.sleep(3)
    g.tell(f"{there} fill -12 99 -12 12 100 12 netherrack", f"{there} fill -12 101 -12 12 106 12 air")
    time.sleep(1)
    g.play()
    time.sleep(1)
    g.tell(f"{there} tp Dev 0.5 101 0.5")
    said = g.finish(60)
    g.check("the script finished", said.endswith(": done"), said)
    x, y, z = g.where()
    g.check("he stands where he was told to", abs(x - 9.5) < 1 and abs(z - 9.5) < 1 and y == 101, (x, y, z))
    g.check("his block is there", g.passes("in the_nether if block 9 101 11 netherrack"))
    g.check("he says so", "hot here" in g.chat(), g.chat())
