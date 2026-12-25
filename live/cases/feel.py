import math
import time

from rig import case, held


def last(g):
    return g.lines()[-1:]


def reach(g, what, seconds, ready):
    """Waits until the last tick looks like this."""
    end = time.time() + seconds
    while time.time() < end:
        if any(ready(t) for t in g.me.ticks()[-3:]):
            return True
        time.sleep(0.1)
    g.check(f"it comes to {what}", False, g.lines()[-6:])
    return False


def grab(g, what, touch, let_go=lambda: None):
    """The player touches something. The script stops with a reason, holds no key, does nothing and goes on with K."""
    before, since = len(g.lines()), g.me.ticks()[-1].n
    touch()
    said = next((line for line in [g.wait_for_new("paused", 5, before)] if line), "")
    g.check(f"{what}: it says that the player has control", said.endswith("you have control"), g.lines()[before:])
    time.sleep(0.4)
    let_go()
    time.sleep(1.5)
    ticks = [t for t in g.me.ticks() if t.n >= since]
    event = next((b.n for a, b in zip(ticks, ticks[1:]) if b.own or abs((b.yaw - a.yaw + 180) % 360 - 180) > 4 or (a.screen and not b.screen)), None)
    if event:
        g.check(f"{what}: no key is held after the tick of the event", all(not held(t) for t in ticks if t.n > event), [held(t) for t in ticks if t.n > event and held(t)][:5])
    g.check(f"{what}: no key is held after that", all(not held(t) for t in ticks[-15:]), [held(t) for t in ticks if held(t)][:5])
    g.check(f"{what}: it does nothing more", len(g.lines()) == before + 1, g.lines()[before:])


STACKS = 26


def fill_bag(g):
    g.tell(*(f"item replace entity Dev container.{slot} with dirt 64" for slot in range(9, 9 + STACKS)))


def holds(name):
    return lambda t: name in held(t)


@case("live.chores")
def grabs(g):
    """The player takes over in a dig, a meal and an open chest, by key and by mouse. K goes on, Shift and K ends it."""
    g.flat()
    g.tell("clear Dev", "fill 0 151 3 0 151 6 deepslate", "setblock 4 151 0 chest")
    fill_bag(g)
    g.give(1, "wooden_pickaxe")
    g.play()
    key = (lambda: g.me.hold("S", True), lambda: g.me.hold("S", False))
    mouse = (lambda: g.me.pull(80), lambda: None)
    for name, touch in (("a dig, by key", key), ("a dig, by mouse", mouse)):
        if reach(g, "a dig", 20, holds("attack")):
            time.sleep(1)
            grab(g, name, *touch)
            if "key" in name:
                g.picture("paused")
            g.me.press("K")
    g.give(8, "bread", 16)
    g.tell("difficulty easy", "effect give Dev hunger 8 255 true")
    for name, touch in (("a meal, by key", key), ("a meal, by mouse", mouse)):
        if reach(g, "a meal", 60, holds("use")):
            grab(g, name, *touch)
            g.me.press("K")
    chest = lambda: reach(g, "an open chest", 90, lambda t: t.screen)
    cursor = (lambda: g.me.pull(60, 40), lambda: None)
    press = (lambda: g.me.press("3"), lambda: None)
    shut = (lambda: g.me.press("E"), lambda: None)
    if chest():
        time.sleep(0.5)
        for name, touch in (("an open chest, by mouse", cursor), ("an open chest, by key", press), ("an open chest, closed with E", shut)):
            grab(g, name, *touch)
            if "mouse" in name:
                g.picture("chest")
            g.me.press("K")
            chest()
            time.sleep(0.6)
    said = g.finish(90)
    g.check("K goes on until the job is done", said == "Chores: done", said)
    g.check("the chest holds every stack", g.ask("data get block 4 151 0 Items", r"block data: (.*)").group(1).count("dirt") == STACKS)
    g.tell("setblock 4 151 0 air", "setblock 4 151 0 chest", "fill 0 151 3 0 151 6 deepslate", "tp Dev 0.5 151 0.5 0 0")
    time.sleep(1)
    for name, ready in (("a dig", holds("attack")), ("an open chest", lambda t: t.screen)):
        g.tell("fill 0 151 3 0 151 6 deepslate" if name == "a dig" else "fill 0 151 3 0 151 6 air")
        fill_bag(g)
        time.sleep(1)
        g.me.press("K")
        if reach(g, name, 40, ready):
            time.sleep(0.5)
            g.me.press("K", "shift")
            time.sleep(1.5)
            g.check(f"Shift and K ends it in {name}", last(g) == ["Chores: stopped"], last(g))
            g.check(f"no key is held after the end in {name}", not any(held(t) for t in g.me.ticks()[-15:]))
            first = g.me.ticks()[-1]
            time.sleep(5)
            g.check(f"it stands still after the end in {name}", math.dist(first[1:4], g.me.ticks()[-1][1:4]) < 0.01)
            if name != "a dig":
                g.me.press("E")
                time.sleep(0.5)


@case("live.chapters")
def edits(g):
    """The script is edited in the middle of a walk, of a dig and in front of an open chest, and each time it goes on."""
    g.flat()
    g.tell("clear Dev", "fill 0 151 3 0 151 11 deepslate", "setblock 3 151 0 chest")
    g.give(0, "dirt", 64)
    g.give(1, "wooden_pickaxe")
    g.play()
    for what, ready, old, new in (
        ("a walk", holds("forward"), "for _ in 0..60 {", "for _ in 0..1 {"),
        ("a dig", holds("attack"), "for n in 0..9i32 {", "for n in 0..1i32 {"),
        ("an open chest", lambda t: t.screen, 'bot.wait(2400)?', 'bot.store("dirt")?'),
    ):
        if reach(g, what, 60, ready):
            before, since = len(g.lines()), g.me.ticks()[-1].n
            g.check(f"marrow dev loads the change in {what}", g.edit(old, new), (g.folder / "dev.txt").read_text()[-300:])
            g.check(f"it goes on after the change in {what}", g.wait_for_new("goes on after", 20, before))
            ticks = [t for t in g.me.ticks() if t.n > since]
            g.check(f"it was in {what} when the change came", any(ready(t) for t in ticks))
    said = g.finish(90)
    g.check("the script says it is done", said == "Chapters: done", said)
    g.check("every line is said once", g.chat() == ["walked", "dug", "carried"], g.chat())
    g.check("the chest holds the dirt", "dirt" in g.ask("data get block 3 151 0", r"block data: (.*)").group(1))


@case("live.moods", single=False, address="2130706433")
def signs(g):
    """Somebody else's server asks for a second press, and the sign shows each state in its own colour."""
    g.flat()
    g.tell("setblock 0 150 3 dirt", "fill 0 151 3 0 152 3 oak_log")
    time.sleep(1)
    g.me.press("K")
    time.sleep(1)
    g.picture("asks")
    g.check("it asks first", any("asks first" in line for line in g.lines()), g.lines())
    g.check("it did not start", not any("started" in line for line in g.lines()))
    time.sleep(2)
    g.play()
    if reach(g, "a dig", 10, holds("attack")):
        time.sleep(0.5)
        g.picture("works")
    if reach(g, "a walk", 10, holds("forward")):
        time.sleep(0.5)
        g.picture("walks")
    g.wait_for("stands still", 15)
    g.picture("waits")
    said = g.finish(30)
    time.sleep(0.5)
    g.picture("trouble")
    g.check("it ends with a reason", said == "Moods: gave up, no diamond_block within 32 blocks", said)
    before = len(g.lines())
    g.me.press("K")
    time.sleep(1)
    g.check("it does not ask a second time", g.lines()[before:before + 1] == ["Moods started"], g.lines()[before:])
    g.me.press("K", "shift")
