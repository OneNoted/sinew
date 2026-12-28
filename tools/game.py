import json
import os
import queue
import signal
import subprocess
import sys
from pathlib import Path

import common
import launcher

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


class Stop:
    """Two signals in a row may interrupt each other in here. A queue bears that, an Event waits for itself forever."""

    def __init__(self):
        self.told = queue.SimpleQueue()

    def set(self, *_):
        self.told.put(True)

    def is_set(self):
        return not self.told.empty()

    def wait(self, seconds=None):
        try:
            self.told.get(timeout=seconds)
        except queue.Empty:
            return False
        self.told.put(True)
        return True


def start(command, folder, log, env=None, **more):
    env = dict(env or common.environment(), ALSOFT_DRIVERS="null")
    with log.open("ab") as output:
        return subprocess.Popen([str(part) for part in command], cwd=folder, stdout=output, stderr=subprocess.STDOUT,
                                env=env, start_new_session=True, **more)


def end_of(process, seconds):
    try:
        process.wait(seconds)
        return True
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        return False


def software(env):
    mesa = next(Path("/usr/share/glvnd/egl_vendor.d").glob("*mesa*.json"), None)
    if not mesa:
        common.stop("Install the Mesa EGL driver to use --no-gpu.")
    env.update(LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe",
               __EGL_VENDOR_LIBRARY_FILENAMES=str(mesa), __GLX_VENDOR_LIBRARY_NAME="mesa",
               LP_NUM_THREADS="2")
    for key in ("DISPLAY", "WAYLAND_DISPLAY"):
        env.pop(key, None)


def launch(folder, name, clot, *, server=None, world=None, wide=False, blur=None, small=False, no_gpu=False, account=None):
    game = folder / "game"
    (game / "saves").mkdir(parents=True, exist_ok=True)
    env = common.environment()
    memory = ["-Xms512M", "-Xmx2500M" if server else "-Xmx4G"]
    width, height = ("1920", "1080") if wide else ("1280", "720")
    options = OPTIONS.replace("guiScale:2", "guiScale:3") + "key_key.use:key.keyboard.r\n" if wide else OPTIONS
    if small:
        memory = ["-Xms128M", "-Xmx900M", "-XX:+UseSerialGC"]
        width, height = "320", "240"
        options = OPTIONS.replace("Distance:8", "Distance:6").replace("maxFps:60", "maxFps:20")
        options += 'renderClouds:"false"\nparticles:2\nentityShadows:false\nmipmapLevels:0\nbiomeBlendRadius:0\nao:false\n'
    if small or no_gpu or sys.platform == "linux" and not (env.get("DISPLAY") or env.get("WAYLAND_DISPLAY")):
        env.update(SDL_VIDEO_DRIVER="offscreen", SDL_VIDEODRIVER="offscreen", VK_DRIVER_FILES="", VK_ICD_FILENAMES="")
    if no_gpu:
        software(env)
    (game / "options.txt").write_text(options)
    java = common.setting("SINEW_JAVA", "java")
    home = common.need("SINEW_MINECRAFT", "a folder with versions/ and assets/ of Minecraft")
    host = common.need("SINEW_MARROW_HOST", "the folder with the two jars of Marrow", common.MARROW / "host")
    version = common.release()["mc"]
    library = common.need("SINEW_MARROW_LIB", "the native library of Marrow", next(common.MARROW.glob("lib/libmarrow.*"), ""))
    flags = ["-Xss8m", "-XX:+UseCompactObjectHeaders", *([f"-javaagent:{blur}={folder / 'blur'}"] if blur else []),
             f"-javaagent:{host}/marrow-agent-core.jar", f"-Xbootclasspath/a:{host}/marrow-bridge-core.jar",
             f"-Dmarrow.gamedir={game}", "-Dmarrow.agent=true", "-Dmarrow.headless=true", f"-Dmarrow.mc={version}",
             f"-Dmarrow.dll={library}", f"-Dmarrow.clot={clot}"]
    if account is not None:
        env["QT_QPA_PLATFORM"] = "offscreen"
        command = launcher.prepare(folder, account, java, ["-XX:+UseSerialGC", *flags], (128, 900), (width, height))
        return start([*command, "--server", server], game, folder / "log.txt", env=env)
    natives = folder / "natives"
    for part in ("java", "jna", "lwjgl", "netty"):
        (natives / part).mkdir(parents=True)
    assets = json.loads((home / f"versions/{version}/{version}.json").read_text())["assetIndex"]["id"]
    join = ["--quickPlayMultiplayer", server] if server else ["--quickPlaySingleplayer", world]
    command = [
        java, *memory, *flags, "-XX:StackShadowPages=32",
        "--enable-native-access=ALL-UNNAMED", "--add-exports", "java.base/jdk.internal.misc=ALL-UNNAMED",
        f"-Djava.library.path={natives}/java", f"-Djna.tmpdir={natives}/jna", f"-Dorg.lwjgl.system.SharedLibraryExtractPath={natives}/lwjgl", f"-Dio.netty.native.workdir={natives}/netty",
        "-cp", (home / f"versions/{version}/classpath.txt").read_text().strip(), "net.minecraft.client.main.Main",
        "--username", name, "--version", version, "--gameDir", game, "--assetsDir", home / "assets", "--assetIndex", assets,
        "--uuid", "0" * 32, "--accessToken", "0", "--versionType", "release", "--width", width, "--height", height, *join,
    ]
    return start(command, game, folder / "log.txt", env=env)
