import json
import subprocess
import sys
import urllib.error
import urllib.request

JOIN = "https://sessionserver.mojang.com/session/minecraft/join"


def read_session(lines):
    found = {}
    for line in lines:
        key, _, value = line.rstrip("\n").partition(" ")
        if key == "sessionId":
            _, found["token"], found["id"] = value.split(":")
        elif key == "userName":
            found["name"] = value
        elif key == "launch":
            break
    return found


def join(session, digest):
    body = json.dumps({"accessToken": session["token"], "selectedProfile": session["id"].replace("-", ""), "serverId": digest}).encode()
    ask = urllib.request.Request(JOIN, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(ask, timeout=20):
            return "ok"
    except urllib.error.HTTPError as no:
        return f"Mojang answered {no.code}"
    except OSError:
        return "Mojang does not answer"


def main():
    order = json.loads(open(sys.argv[1]).read())
    session = read_session(sys.stdin)
    if set(session) != {"token", "id", "name"}:
        sys.exit("error: the launcher gave no account")
    with open(order["log"], "w") as log:
        bot = subprocess.Popen([*order["command"], "--session", "--name", session["name"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True)
        for line in bot.stdout:
            word, _, digest = line.strip().partition(" ")
            if word == "join":
                bot.stdin.write(join(session, digest) + "\n")
                bot.stdin.flush()
        return bot.wait()


if __name__ == "__main__":
    sys.exit(main())
