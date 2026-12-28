import json
import math
import os
import subprocess
import sys
import time

import common
from cases.work import chest_beside
from rig import case


def ask(g, *words):
    done = subprocess.run([sys.executable, common.ROOT / "tools/agent", "--game-dir", g.me.game, *words], capture_output=True, text=True, timeout=400)
    return json.loads(done.stdout) if done.returncode == 0 else done.stderr


def do(g, *orders, seconds=45):
    return ask(g, "do", *map(json.dumps, orders), "--seconds", str(seconds))


@case("stand_in", single=False)
def orders(g):
    """An agent collects, stores and crafts through tools/agent, is told why something fails, and the player takes over with one key."""
    g.stand()
    g.tell("clear Dev")
    g.give(0, "iron_axe")
    g.check("without K it says who has to press it", "presses K" in ask(g, "status").get("help", ""))
    g.play()
    first = do(g, {"verb": "collect", "item": "oak_log", "count": 6}, {"verb": "craft", "item": "crafting_table"}, {"verb": "find", "item": "*_log", "count": 3}, {"verb": "dig", "at": [0, -200, 0]}, seconds=60)
    answers = first["answers"]
    g.check("he collected and crafted", answers[0]["ok"] and answers[1]["ok"], answers)
    g.check("the server agrees", g.bag().get("crafting_table", 0) == 1 and g.bag().get("oak_log", 0) >= 1, g.bag())
    g.check("he found three logs", len(answers[2].get("value", [])) == 3, answers[2])
    g.check("what cannot be done has a reason", answers[3]["ok"] is False and answers[3]["why"], answers[3])
    state = ask(g, "status")
    g.check("the state names what he carries", state["bag"].get("crafting_table") == 1 and state["mode"] == "works", state)
    x, y, z = map(int, g.where())
    long = do(g, {"verb": "goto", "at": [x + 60, z]}, seconds=1)
    g.check("a long order goes on", long["answers"][0]["ok"] is None, long)
    ask(g, "stop")
    ended = ask(g, "do", json.dumps({"verb": "say", "text": "I am back"}), "--seconds", "10")
    g.check("he can be called back", ended["answers"][0]["ok"] and "I am back" in g.chat(), ended)
    do(g, {"verb": "goto", "at": [x - 60, z]}, seconds=1)
    g.me.press("W")
    g.check("a key gives the body back", bool(g.wait_for("you have control", 5)))
    end = time.time() + 3
    while (paused := ask(g, "status"))["mode"] != "paused" and time.time() < end:
        time.sleep(0.2)
    g.check("the agent is told", paused["mode"] == "paused" and "K hands over" in paused["help"], paused)
    g.check("a wrong order is refused before he moves", "needs item" in ask(g, "do", '{"verb": "collect"}'))
    g.ended = time.time()
    talk = "\n".join(map(json.dumps, [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "status", "arguments": {}}}]))
    said = subprocess.run([sys.executable, common.ROOT / "tools/agent", "--game-dir", g.me.game, "mcp"], input=talk + "\n", capture_output=True, text=True, timeout=20).stdout.splitlines()
    g.check("it speaks MCP", len(said) == 3 and len(json.loads(said[1])["result"]["tools"]) == 4 and "mode" in json.loads(said[2])["result"]["content"][0]["text"], said)


def natural(g, order, kinds, seconds):
    x, y, z = (math.floor(part + 0.01) for part in g.where())
    chest = chest_beside(g)
    order = dict(order, at=[x + a if i % 3 == 0 else z + a if i % 3 == 2 else a for i, a in enumerate(order["at"])], chest=list(chest))
    g.play()
    got = do(g, order, seconds=seconds)
    g.note("answer", got["answers"][0])
    g.note("carries", got["state"]["bag"])
    g.note("doing", got["state"].get("doing"))
    g.check("he finished", got["answers"][0]["ok"], got["answers"][0])
    g.me.press("K", "shift")
    g.finish(10)
    world = g.saved()
    x1, y1, z1, x2, y2, z2 = order["at"]
    left = [spot for kind in kinds for spot in world.find(kind, (x, y, z), 60) if x1 <= spot[0] <= x2 and y1 <= spot[1] <= y2 and z1 <= spot[2] <= z2]
    g.note("left in the area", left[:20])
    return got, world, left


@case("stand_in", places=((300, 300), (-1500, 1200)), single=False, named=True)
def real_forest(g):
    """Clears 40 by 40 blocks of a forest that grew by itself. It only plays when it is named."""
    g.stand()
    g.tell("clear Dev")
    for slot in (0, 1, 2):
        g.give(slot, "diamond_axe")
    g.give(8, "bread", 64)
    natural(g, {"verb": "fell", "at": [-20, 50, -20, 20, 110, 20]}, ["_log"], 280)


@case("stand_in", places=((300, 300), (-1500, 1200)), single=False, named=True)
def real_ore(g):
    """Digs out all iron and copper of an untouched piece of ground. It only plays when it is named."""
    g.stand()
    g.tell("clear Dev")
    for slot in (0, 1, 2):
        g.give(slot, "diamond_pickaxe")
    g.give(3, "dirt", 32)
    g.give(4, "torch", 64)
    g.give(8, "bread", 64)
    natural(g, {"verb": "mine", "item": "*iron_ore", "at": [-24, 20, -24, 24, 62, 24]}, ["iron_ore"], int(os.environ.get("SINEW_LONG", 280)))
