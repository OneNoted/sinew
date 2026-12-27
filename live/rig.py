import http.client
import json
import math
import os
import re
import shutil
import signal
import socket
import subprocess
import threading
import time
from collections import namedtuple
from pathlib import Path

import common
from world import World, count

CASES = {}
Case = namedtuple("Case", "name play about script places friend seconds single server more blurs address wide named alone")
Tick = namedtuple("Tick", "n x y z yaw pitch held own flags health food loaded frames jump screen same")
ALL_CHUNKS = 81
SEED = 4242
GROUND, WATER = 1, 4
NAMES = ["forward", "back", "left", "right", "jump", "sneak", "sprint", "attack", "use"]
OPTIONS = """version:5141
graphicsPreset:"custom"
renderDistance:8
simulationDistance:8
enableVsync:false
maxFps:60
guiScale:2
soundCategory_master:0.0
soundCategory_music:0.0
narrator:0
tutorialStep:none
onboardAccessibility:false
pauseOnLostFocus:false
inactivityFpsLimit:"minimized"
skipMultiplayerWarning:true
joinedFirstServer:true
"""
PROPERTIES = """online-mode=false
white-list=false
enforce-whitelist=false
server-ip=127.0.0.1
server-port={port}
level-seed={seed}
view-distance=8
simulation-distance=8
spawn-protection=0
gamemode=survival
difficulty=peaceful
enable-query=false
enable-rcon=false
management-server-enabled=false
pause-when-empty-seconds=0
max-tick-time=-1
"""


class Broken(Exception):
    """The run itself failed, so it says nothing about Sinew."""


def case(script, places=((300, 300),), friend="", seconds=240, single=True, server=True, more="", blurs=False, address="127.0.0.1", wide=False, named=False, alone=False):
    """Registers a live case. The function plays it, its doc line says what it proves.

    `more` are lines for server.properties. With `blurs` the game can lose the mouse, as it does when the window is in the background.
    `address` is another spelling of this machine, `wide` makes the window larger and puts the use key on R, and a `named` case only plays when it is named."""

    def add(play):
        name = play.__name__.replace("_", "-")
        CASES[name] = Case(name, play, play.__doc__.strip(), script, places, friend, seconds, single, server, more, blurs, address, wide, named, alone)
        return play

    return add


def until(ready, seconds, what):
    end = time.time() + seconds
    while time.time() < end:
        found = ready()
        if found:
            return found
        time.sleep(0.1)
    raise Broken(f"{what} did not happen in {seconds} seconds")


def start(command, folder, log, **more):
    env = dict(common.environment(), ALSOFT_DRIVERS="null")
    return subprocess.Popen([str(part) for part in command], cwd=folder, stdout=log.open("ab"), stderr=subprocess.STDOUT, env=env, start_new_session=True, **more)


def end_of(process, seconds):
    try:
        process.wait(seconds)
        return True
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        return False


def started(process, ready, what):
    """Waits for the start of a program and ends one that hangs, because nobody else knows it yet."""
    try:
        until(lambda: ready() or process.poll() is not None, 240, what)
    except Broken:
        end_of(process, 0)
        raise


class Server:
    """An untouched Minecraft server on this machine."""

    def __init__(self, folder, more=""):
        self.folder, self.log = folder, folder / "log.txt"
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "eula.txt").write_text("eula=true\n")
        (folder / "server.properties").write_text(PROPERTIES.format(port=self.port, seed=SEED) + more + "\n")
        jar = common.need("SINEW_SERVER", "the server.jar of Minecraft " + common.release()["mc"])
        libraries = common.WORK / "server"
        libraries.mkdir(parents=True, exist_ok=True)
        self.process = start([common.setting("SINEW_JAVA", "java"), "-Xmx2G", f"-DbundlerRepoDir={libraries}", "-jar", jar, "nogui"], folder, self.log, stdin=subprocess.PIPE)
        started(self.process, lambda: "Done (" in self.text(), "the start of the server")
        if self.process.poll() is not None:
            raise Broken("the server ended while it started, see " + str(self.log))

    def text(self):
        return self.log.read_text(errors="replace") if self.log.exists() else ""

    def tell(self, line):
        self.process.stdin.write((line + "\n").encode())
        self.process.stdin.flush()

    def stop(self):
        if self.process.poll() is None:
            self.tell("stop")
            if not end_of(self.process, 180):
                raise Broken("the server did not save its world in 180 seconds")


class Film:
    """Sixty pictures for each second of game time, joined to one film.

    Pictures take longer than a frame, so the ticks of the game run slower while the film is made. The film plays at the usual speed."""

    def __init__(self, game, path, rate):
        self.game, self.path, self.rate, self.over = game, path, rate, False
        self.taken, self.late, self.captions = 0, 0, []

    def __enter__(self):
        self.game.tell(f"tick rate {self.rate}")
        self.game.me.slower = 20 / self.rate
        time.sleep(1)
        self.encoder = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", "60", "-c:v", "png", "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(self.path)], stdin=subprocess.PIPE)
        self.camera = threading.Thread(target=self.shoot, daemon=True)
        self.camera.start()
        return self

    def caption(self, text):
        """Remembers a line for this moment of the film."""
        self.captions.append((self.taken / 60, text))

    def shoot(self):
        gate = json.loads((self.game.me.game / ".marrow/control.json").read_text())
        began, picture = time.time(), b""
        while not self.over:
            due = began + self.taken * self.game.me.slower / 60
            time.sleep(max(0, due - time.time()))
            if time.time() < due + self.game.me.slower / 60 or not picture:
                door = http.client.HTTPConnection("127.0.0.1", gate["port"], timeout=20)
                door.request("GET", "/screenshot", headers={"Authorization": "Bearer " + gate["token"]})
                answer = door.getresponse()
                found = answer.read()
                if answer.status == 200:
                    picture = found
            else:
                self.late += 1
            self.encoder.stdin.write(picture)
            self.taken += 1

    def __exit__(self, *_):
        self.over = True
        self.camera.join(30)
        self.encoder.stdin.close()
        self.encoder.wait(600)
        self.game.tell("tick rate 20")
        self.game.me.slower = 1
        self.game.note("pictures in the film", self.taken)
        self.game.note("pictures that came too late and were shown twice", self.late)


class Client:
    """A real game without a window. Keys and mouse go through the handlers of the game."""

    def __init__(self, folder, name, clot, server=None, world=None, blurs=False, address="127.0.0.1", wide=False):
        self.folder, self.name, self.game, self.log = folder, name, folder / "game", folder / "log.txt"
        self.entries, self.lost, self.next, self.quits = [], 0, 1, False
        (self.game / "saves").mkdir(parents=True)
        (self.game / "options.txt").write_text(OPTIONS.replace("guiScale:2", "guiScale:3") + "key_key.use:key.keyboard.r\n" if wide else OPTIONS)
        self.slower = 1
        if world:
            shutil.copytree(world, self.game / "saves/lab")
        home = common.need("SINEW_MINECRAFT", "a folder with versions/ and assets/ of Minecraft")
        host = common.need("SINEW_MARROW_HOST", "the folder with the two jars of Marrow", common.MARROW / "host")
        version = common.release()["mc"]
        natives = folder / "natives"
        for part in ("java", "jna", "lwjgl", "netty"):
            (natives / part).mkdir(parents=True)
        assets = json.loads((home / f"versions/{version}/{version}.json").read_text())["assetIndex"]["id"]
        join = ["--quickPlayMultiplayer", f"{address}:{server.port}"] if server else ["--quickPlaySingleplayer", "lab"]
        command = [
            common.setting("SINEW_JAVA", "java"), "-Xms512M", "-Xmx2500M" if server else "-Xmx4G", "-Xss8m", "-XX:+UseCompactObjectHeaders", "-XX:StackShadowPages=32", *([f"-javaagent:{blur()}={folder / 'blur'}"] if blurs else []),
            f"-javaagent:{host}/marrow-agent-core.jar", f"-Xbootclasspath/a:{host}/marrow-bridge-core.jar",
            "--enable-native-access=ALL-UNNAMED", "--add-exports", "java.base/jdk.internal.misc=ALL-UNNAMED",
            f"-Djava.library.path={natives}/java", f"-Djna.tmpdir={natives}/jna", f"-Dorg.lwjgl.system.SharedLibraryExtractPath={natives}/lwjgl", f"-Dio.netty.native.workdir={natives}/netty",
            f"-Dmarrow.gamedir={self.game}", "-Dmarrow.agent=true", "-Dmarrow.headless=true", f"-Dmarrow.mc={version}",
            f"-Dmarrow.dll={common.need('SINEW_MARROW_LIB', 'the native library of Marrow', next(common.MARROW.glob('lib/libmarrow.*'), ''))}", f"-Dmarrow.clot={clot}",
            "-cp", (home / f"versions/{version}/classpath.txt").read_text().strip(), "net.minecraft.client.main.Main",
            "--username", name, "--version", version, "--gameDir", self.game, "--assetsDir", home / "assets", "--assetIndex", assets,
            "--uuid", "0" * 32, "--accessToken", "0", "--versionType", "release", "--width", "1920" if wide else "1280", "--height", "1080" if wide else "720", *join,
        ]
        self.process = start(command, self.game, self.log)
        joined = f"{name} joined the game"
        started(self.process, lambda: joined in (server or self).text(), f"{name} joining")
        if self.process.poll() is not None:
            raise Broken(f"the game of {name} ended while it started, see {self.log}")
        self.reader = threading.Thread(target=self.follow, daemon=True)
        self.reader.start()

    def text(self):
        return self.log.read_text(errors="replace") if self.log.exists() else ""

    def drive(self, *words):
        done = subprocess.run(common.marrow("drive", *words, "--game-dir", self.game), capture_output=True, text=True, env=common.environment())
        return done.stdout

    def act(self, **what):
        return self.drive("act", json.dumps(what))

    def follow(self):
        while not self.quits:
            self.read()
            time.sleep(0.3)

    def read(self):
        try:
            found = json.loads(self.drive("logs"))["entries"]
        except (ValueError, KeyError):
            return
        for entry in found:
            if entry["seq"] >= self.next:
                self.lost += entry["seq"] - self.next
                self.next = entry["seq"] + 1
                self.entries.append((entry["mod_id"], entry["msg"]))

    def press(self, key, *mods):
        self.act(type="key", key=named(key), action="tap", mods=list(mods))

    def hold(self, key, down):
        self.act(type="key", key=named(key), action="down" if down else "up")

    def pull(self, dx, dy=0):
        self.act(type="mouse_move", relative=True, dx=dx, dy=dy)

    def say(self, text):
        self.drive("chat", text)

    def blur(self):
        """Lets the game lose the mouse without a screen, the way it does when somebody clicks into another window."""
        (self.folder / "blur").touch()
        until(lambda: "the game lost the mouse" in self.text(), 10, "losing the mouse")

    def quit(self):
        if self.process.poll() is None:
            self.quits = True
            self.reader.join(10)
            self.read()
            self.act(type="quit")
            end_of(self.process, 90)

    def ticks(self):
        found = []
        for mod, line in list(self.entries):
            if mod == "eyes" and line[:1].isdigit():
                found.append(Tick(*[float(word) if "." in word or "e" in word else int(word) for word in line.split()]))
        return found


class Game:
    """What a case works with: the world, the player and the truth about both."""

    def __init__(self, what, folder, staged, single, place):
        self.case, self.folder, self.staged, self.single, self.place = what, folder, staged, single, place
        self.me, self.friend, self.server, self.world = None, None, None, None
        self.checks, self.notes, self.first, self.began, self.ended = [], {}, 0, 0, 0

    def open(self, clot):
        """Starts the server and the games of a copy of the world."""
        if not self.single:
            shutil.copytree(the_world(), self.folder / "server/world")
            self.server = Server(self.folder / "server", self.case.more)
        self.me = Client(self.folder / "Dev", "Dev", clot, self.server, the_world() if self.single else None, self.case.blurs, self.case.address, self.case.wide)
        if self.case.friend:
            self.friend = Client(self.folder / self.case.friend, self.case.friend, clot, self.server)

    def tell(self, *lines):
        """Runs commands with the rights of the server."""
        for line in lines:
            if self.server:
                self.server.tell(line)
            else:
                self.me.act(type="cmd", text="/" + line)

    def ask(self, line, answer, seconds=20):
        """Runs a command and waits for the answer that fits the pattern."""
        text = (self.server or self.me).text
        before = len(text())
        self.tell(line)
        return until(lambda: re.search(answer, text()[before:]), seconds, f"an answer to /{line}")

    def where(self, who="Dev"):
        """The place of a player as the server knows it."""
        return tuple(float(part) for part in self.ask(f"data get entity {who} Pos", rf"{who} has the following entity data: \[(\S+)d, (\S+)d, (\S+)d\]").groups())

    def bag(self, who="Dev"):
        """What a player carries as the server knows it, as numbers by item name."""
        text = self.ask(f"data get entity {who} Inventory", rf"{who} has the following entity data: (\[.*\])").group(1)
        found = {}
        for one in re.split(r"(?=\{)", text):
            name, number = re.search(r'id: "minecraft:(\w+)"', one), re.search(r"count: (\d+)", one)
            if name:
                found[name.group(1)] = found.get(name.group(1), 0) + (int(number.group(1)) if number else 1)
        return found

    def chat(self, who="Dev"):
        """The lines a player wrote in chat, as the server saw them."""
        return re.findall(rf"\[Server thread/INFO\]: (?:\[Not Secure\] )?<{who}> (.*)", (self.server or self.me).text())

    def stand(self, x=None, z=None, who=None):
        """Puts a player on the ground of a place, beside a tree and not on or in it, and waits until everything around it is loaded."""
        x, z = self.place if x is None else (x, z)
        one = who or self.me
        self.calm()
        self.hover(one, x + 0.5, 200, z + 0.5)
        for x in range(x, x + 24, 3):
            top = f"execute in overworld positioned {x}.5 0 {z}.5 positioned over motion_blocking_no_leaves"
            on_a_log, free = (self.ask(f"{top} if block {test}", r"Test (passed|failed)").group(1) == "passed" for test in ("~ ~-1 ~ #minecraft:logs", "~ ~1 ~ air"))
            if free and not on_a_log:
                break
        self.land(one, f"{top} run tp {one.name} ~ ~ ~")

    def flat(self, height=150, length=24, floor="stone"):
        """Puts the player on a platform in the air. It reaches further to the east."""
        self.calm()
        self.hover(self.me, 0.5, height + 20, 0.5)
        self.tell(f"fill -12 {height} -12 {length} {height} 14 {floor}", f"fill -12 {height + 1} -12 {length} {height + 8} 14 air")
        self.land(self.me, f"tp Dev 0.5 {height + 1} 0.5 0 0")
        return height + 1

    def calm(self):
        self.tell("difficulty peaceful", "gamerule spawn_mobs false", "gamerule advance_time false", "time set day", "weather clear")

    def hover(self, one, x, y, z):
        """Holds a player in the air, where nothing can hurt him, until everything around the place is loaded."""
        self.tell(f"gamemode spectator {one.name}", f"tp {one.name} {x} {y} {z}")
        until(lambda: any(t.loaded == ALL_CHUNKS and math.dist((t.x, t.z), (x, z)) < 1 for t in one.ticks()[-3:]), 120, f"loading the chunks around {x} {z}")

    def land(self, one, command):
        """Runs a command that puts a hovering player on the ground and waits until he stood there for a second."""
        self.tell(command, f"gamemode survival {one.name}")
        spot, since = self.where(one.name), one.ticks()[-1].n

        def ready():
            last = [t for t in one.ticks()[-60:] if t.n > since][-20:]
            return len(last) == 20 and all(t.flags & (GROUND | WATER) and t.loaded == ALL_CHUNKS and math.dist(t[1:4], spot) < 1 for t in last)

        until(ready, 60, f"{one.name} standing at {' '.join(f'{part:.1f}' for part in spot)}")

    def give(self, slot, item, number=1):
        """Puts items into a hotbar slot, counted from 0."""
        self.tell(f"item replace entity Dev hotbar.{slot} with {item} {number}")

    def put(self, name, dx=0, dy=0, dz=0):
        """Puts a block near the feet of the player and answers where."""
        x, y, z = self.where()
        spot = (math.floor(x) + dx, math.floor(y + 0.01) + dy, math.floor(z) + dz)
        self.tell(f"setblock {spot[0]} {spot[1]} {spot[2]} {name}")
        return spot

    def play(self, key="K"):
        """Starts the script and the clock, after the last commands reached the game."""
        self.where()
        time.sleep(0.5)
        self.first, self.began = self.me.ticks()[-1].n, time.time()
        self.me.press(key)
        self.wait_for("started", 10)

    def lines(self):
        """What the script wrote into the log of the game."""
        return [line for mod, line in list(self.me.entries) if mod not in ("eyes", "sinew")]

    def wait_for(self, text, seconds):
        """Waits for a line of the script and answers it, or answers nothing when the time is over."""
        try:
            return until(lambda: next((line for line in self.lines() if text in line), None), seconds, text)
        except Broken:
            return ""

    def wait_for_new(self, text, seconds, before):
        """Waits for a line that comes after the first `before` ones."""
        try:
            return until(lambda: next((line for line in self.lines()[before:] if text in line), None), seconds, text)
        except Broken:
            return ""

    def finish(self, seconds):
        """Waits for the end of the script and answers its last line."""
        name = common.title(self.case.script.split(".")[-1])
        said = self.wait_for(f"{name}: ", seconds)
        self.ended = time.time()
        return said or f"no end after {seconds} seconds"

    def edit(self, old, new):
        """Changes the script and lets `marrow dev` load it into the running game."""
        folder = self.staged / self.case.script.split(".")[-1]
        common.change(next((path for path in folder.glob("*.blood") if old in path.read_text()), folder / "lib.blood"), old, new)
        done = common.reload(self.staged, self.me.game)
        (self.folder / "dev.txt").write_text(done.stdout + done.stderr)
        return done.returncode == 0

    def film(self, name, rate):
        return Film(self, self.folder / f"{name}.mp4", rate)

    def picture(self, name):
        self.me.drive("shot", "--out", str(self.folder / f"{name}.png"))

    def check(self, what, good, seen=""):
        self.checks.append((what, bool(good), str(seen)))

    def note(self, what, value):
        self.notes[what] = value

    def saved(self):
        """Closes the game and the server and answers the world they wrote."""
        if not self.world:
            self.close()
            self.world = World(self.folder / ("Dev/game/saves/lab" if self.single else "server/world"))
        return self.world

    def close(self):
        for one in (self.friend, self.me):
            if one:
                one.quit()
        if self.server:
            self.server.stop()

    def measure(self):
        """Numbers of the walk, from the start of the script to its end."""
        way = [t for t in self.me.ticks() if self.first and t.n >= self.first]
        steps = [(a, b) for a, b in zip(way, way[1:]) if b.n == a.n + 1 and math.dist(a[1:4], b[1:4]) < 2]
        far = sum(math.hypot(b.x - a.x, b.z - a.z) for a, b in steps)
        turned = sum(abs((b.yaw - a.yaw + 180) % 360 - 180) for a, b in steps)
        cost = next((line for line in reversed(self.lines()) if " ticks, " in line and " in the middle" in line), "")
        took = round((self.ended or time.time()) - self.began, 1) if self.began else ""
        same = sorted(t.same for t in way) or [0]
        self.note("the same small sum in each tick, in microseconds", {"in the middle": same[len(same) // 2], "at most": same[-1], "above 2 ms": sum(one > 2000 for one in same)})
        return {"took": took, "walked": round(far, 1), "turned": round(turned / far, 1) if far > 5 else None, "cost": cost.partition(" took ")[2], "lost": self.me.lost}

    def leave(self):
        for one in (self.friend, self.me):
            if one:
                one.quits = True
                if one.process.poll() is None:
                    end_of(one.process, 0)
        if self.server and self.server.process.poll() is None:
            end_of(self.server.process, 0)
        if self.me:
            text = "\n".join(f"{mod} {line}" for mod, line in self.me.entries)
            (self.folder / "lines.txt").write_text(text + "\n")
        for heavy in ("Dev/game", "Dev/natives", f"{self.case.friend}/game", f"{self.case.friend}/natives", "server/world"):
            if not heavy.startswith("/"):
                shutil.rmtree(self.folder / heavy, ignore_errors=True)


def named(key):
    """The name of a key the way Marrow wants it: K is KeyK and 3 is Digit3."""
    return f"Digit{key}" if key.isdigit() else f"Key{key}" if len(key) == 1 else key


def held(tick):
    """The keys that the script holds in this tick, without those of the player."""
    return [name for i, name in enumerate(NAMES) if (tick.held & ~tick.own) >> i & 1]


def blur():
    """The small program that takes the mouse from the game, because no command of Marrow can."""
    jar, home = common.WORK / "blur.jar", Path(common.setting("SINEW_JAVA", "java")).parent
    if not jar.exists():
        made = common.WORK / "blur"
        made.mkdir(parents=True, exist_ok=True)
        (made / "manifest").write_text("Premain-Class: Blur\n")
        for command in ([home / "javac", "-d", made, common.ROOT / "live/Blur.java"], [home / "jar", "cfm", jar, made / "manifest", "-C", made, "."]):
            subprocess.run([str(part) for part in command], check=True)
    return jar


def the_world():
    """The world every run starts from. It is made once from one seed."""
    folder = common.WORK / "world"
    if not (folder / "level.dat").exists():
        made = common.WORK / "making"
        shutil.rmtree(made, ignore_errors=True)
        server = Server(made)
        server.stop()
        shutil.move(made / "world", folder)
        shutil.rmtree(made)
        (folder / "session.lock").unlink(missing_ok=True)
    return folder
