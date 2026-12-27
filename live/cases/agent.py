import json
import subprocess
import sys
import time

import common
from rig import case


def ask(g, *words):
    done = subprocess.run([sys.executable, common.ROOT / "tools/agent", "--game-dir", g.me.game, *words], capture_output=True, text=True, timeout=120)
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
    paused = ask(g, "status")
    g.check("the agent is told", paused["mode"] == "paused" and "K hands over" in paused["help"], paused)
    g.check("a wrong order is refused before he moves", "needs item" in ask(g, "do", '{"verb": "collect"}'))
    g.ended = time.time()
    talk = "\n".join(map(json.dumps, [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "status", "arguments": {}}}]))
    said = subprocess.run([sys.executable, common.ROOT / "tools/agent", "--game-dir", g.me.game, "mcp"], input=talk + "\n", capture_output=True, text=True, timeout=20).stdout.splitlines()
    g.check("it speaks MCP", len(said) == 3 and len(json.loads(said[1])["result"]["tools"]) == 4 and "mode" in json.loads(said[2])["result"]["content"][0]["text"], said)
