import math
import time

from rig import case, held


def carry_axe_and_bread(g):
    g.tell("clear Dev")
    g.give(2, "iron_axe")
    g.give(8, "bread", 16)


@case("lumberjack")
def forest(g):
    """The three line script puts 16 logs into the chest and eats in between."""
    g.stand()
    carry_axe_and_bread(g)
    chest = g.put("chest", dx=2)
    g.tell("difficulty easy", "effect give Dev hunger 14 120")
    g.play()
    g.wait_for("next", 6)
    g.picture("middle")
    said = g.finish(200)
    g.picture("end")
    g.check("the script says it is done", said == "Lumberjack: done", said)
    g.check("it ate", any("breaks in" in line for line in g.lines()))
    logs = g.saved().items(chest)
    g.check("16 logs in the chest of the saved world", logs.get("oak_log", 0) >= 16, logs)


@case("live.roam", places=((300, 300), (-1500, 1200), (900, -600), (150, -350)))
def roam(g):
    """Seventy blocks through the wild and back home."""
    g.stand()
    home = g.me.ticks()[-1]
    g.play()
    g.wait_for("nothing", 5)
    g.picture("way")
    said = g.finish(150)
    g.check("the script says it is done", said == "Roam: done", said)
    g.check("it was seventy blocks away", max(t.x - home.x for t in g.me.ticks()[-3000:]) >= 69)
    last = g.me.ticks()[-1]
    x, _, z = (last.x, last.y, last.z) if g.single else g.where()
    g.check("it stands at home again", math.dist((x, z), (home.x, home.z)) <= 3.5, f"{math.dist((x, z), (home.x, home.z)):.1f} blocks away")


@case("live.roam")
def take_over(g):
    """A key and a mouse move of the player each stop the script in the same tick, K goes on, Shift and K ends it."""
    g.stand()
    g.play()
    time.sleep(4)
    for what, touch, let_go in (
        ("key", lambda: g.me.hold("S", True), lambda: g.me.hold("S", False)),
        ("mouse", lambda: g.me.pull(60), lambda: None),
    ):
        g.check(f"it walks before the {what}", any("forward" in held(t) for t in g.me.ticks()[-10:]))
        before = len(g.lines())
        touch()
        time.sleep(1)
        let_go()
        time.sleep(1)
        g.check(f"it says so after the {what}", "Roam paused: you have control" in g.lines()[before:], g.lines()[before:])
        g.check(f"no key is held after the {what}", not any(held(t) for t in g.me.ticks()[-15:]))
        if what == "key":
            late = [n for n, t in enumerate(t for t in g.me.ticks() if t.own) if held(t)]
            g.check("nothing is held from the second tick of the key on", all(n < 1 for n in late), late)
        g.picture(what)
        g.me.press("K")
        time.sleep(2.5)
        g.check(f"K goes on after the {what}", any("forward" in held(t) for t in g.me.ticks()[-20:]))
    g.me.press("K", "shift")
    time.sleep(1.5)
    g.check("Shift and K ends it", g.lines()[-1:] == ["Roam: stopped"], g.lines()[-1:])
    first = g.me.ticks()[-1]
    time.sleep(5)
    last = g.me.ticks()[-1]
    g.check("it stands still for five seconds after that", math.dist(first[1:4], last[1:4]) < 0.01 and not held(last), f"{math.dist(first[1:4], last[1:4]):.3f} blocks")


@case("live.edited")
def edit(g):
    """A line of the script is changed while a later one runs, and the script goes on from there."""
    g.flat()
    g.play()
    g.check("it says the old line", g.wait_for("stands still", 20), g.lines())
    g.check("marrow dev loads the change", g.edit('bot.say("before the edit")?\n    bot.wait(1200)?', 'bot.say("after the edit")?\n    bot.wait(10)?'))
    said = g.finish(60)
    g.check("the script says it is done", said == "Edited: done", said)
    g.check("it goes on from the changed line", any("goes on from 'say after the edit'" in line for line in g.lines()), g.lines())
    g.check("both lines are in the chat, each once", g.chat() == ["before the edit", "after the edit"], g.chat())
    x, _, z = g.where()
    g.check("it is home again", math.dist((x, z), (0.5, 0.5)) <= 2.5, f"{x:.1f} {z:.1f}")


@case("cookbook.echo", friend="Ann", single=False)
def echo(g):
    """Another player talks and gets an answer."""
    g.flat()
    g.tell("tp Ann 5.5 151 0.5")
    g.friend.say("too early")
    time.sleep(1)
    g.play()
    time.sleep(1)
    for line in ("hello", "one more"):
        g.friend.say(line)
        time.sleep(3)
    g.check("the server saw both answers and nothing else", g.chat() == ["Ann said hello", "Ann said one more"], g.chat())


@case("cookbook.come_here", friend="Ann", single=False)
def two_clients(g):
    """Another player writes "come" twice, and the script walks to where that player stands."""
    g.flat(length=40)
    g.play()
    for x, z in ((20.5, 6.5), (-6.5, -8.5)):
        g.tell(f"tp Ann {x} 151 {z}")
        time.sleep(1.5)
        g.friend.say("come")
        time.sleep(8)
        far = math.dist(g.where(), g.where("Ann"))
        g.check(f"it stands beside Ann at {x} {z}", far <= 3.5, f"{far:.1f} blocks away")
        g.picture(f"at {x} {z}")


@case("calls")
def calls(g):
    """Every newer call of Marrow answers what the server knows."""
    g.flat()
    g.tell("clear Dev")
    g.give(2, "iron_axe[damage=40]")
    g.tell("summon item 3.5 151 0.5 {Item:{id:oak_log,count:7},PickupDelay:32767,Age:-32768}", "summon cow 0.5 151 6.5 {CustomName:Bella,NoAI:1b}", "time set 6000", "weather rain")
    g.me.press("3")
    time.sleep(8)
    g.me.press("J")
    time.sleep(1.5)
    seen = " | ".join(g.lines())
    address = "" if g.single else f"127.0.0.1:{g.server.port}"
    for what, text in (
        ("server_address", f"server_address '{address}'"),
        ("world_info", "difficulty=0 from=-64 height=384"),
        ("world_info time", "world_info time=6000"),
        ("entity_item of a dropped stack", "entity item holds 7 oak_log"),
        ("entity_item and details of a hand", "entity player holds 1 iron_axe used=40 name='' me=true"),
        ("entity_custom_name", "name='Bella'"),
    ):
        g.check(what, text in seen, seen)
    g.check("world_info rain", "rain=0.0 " not in seen)
    g.tell("kill Dev")
    time.sleep(4)
    seen = " | ".join(g.lines())
    g.check("respawn", "respawn asked" in seen and "alive at" in seen, seen[-120:])
