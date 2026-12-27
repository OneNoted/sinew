import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SDK = ROOT / "sdk"
MARROW = ROOT / ".marrow"


def read_env(path):
    lines = path.read_text().splitlines() if path.exists() else []
    return dict(line.split("=", 1) for line in lines if "=" in line)


LOCAL = read_env(ROOT / "local.env")


def setting(name, default=""):
    return os.path.expandvars(os.path.expanduser(os.environ.get(name) or LOCAL.get(name) or default))


def need(name, what, default=""):
    value = setting(name, str(default))
    if not value or not Path(value).exists():
        stop(f"{name} must name {what}. Set it in the environment or in local.env, see local.env.example.")
    return Path(value)


WORK = Path(setting("SINEW_WORK", str(ROOT / ".work"))).absolute()


def stop(why):
    sys.exit(f"error: {why}")


def environment():
    env = dict(os.environ)
    (WORK / "tmp").mkdir(parents=True, exist_ok=True)
    env["TMPDIR"] = str(WORK / "tmp")
    home = setting("SINEW_BLOOD_HOME")
    if home:
        env["PATH"] = home + os.pathsep + env.get("PATH", "")
        env["BLOOD_STD_STORE"] = str(Path(home) / "std-store")
        env.setdefault("BLOOD_TOOLCHAIN", "local")
    elif (MARROW / "release.json").exists():
        env.setdefault("BLOOD_TOOLCHAIN", release()["blood"])
    return env


def blood(*args):
    own = setting("SINEW_BLOOD", "blood")
    if own == "blood":
        own = shlex.join(["blood", "--no-color", "--db", str(WORK / "db")])
    return [*shlex.split(own), *args]


def marrow(*args):
    return [*shlex.split(setting("SINEW_MARROW", shlex.quote(str(MARROW / "bin/marrow")))), *map(str, args)]


def release():
    """What `tools/sdk` fetched: the version of Marrow and the Minecraft and Blood it belongs to."""
    file = MARROW / "release.json"
    if not file.exists() or not (SDK / "from.txt").exists():
        stop("Marrow is missing. Run tools/sdk.")
    return json.loads(file.read_text())


def run(command, gigabytes=0, **more):
    """Runs a command. One that needs memory waits for its turn with SINEW_ROOM, unless this program had its turn already."""
    env = environment()
    if gigabytes and not env.get("SINEW_HAS_ROOM"):
        room = shlex.split(setting("SINEW_ROOM"))
        command = [*room, str(gigabytes), *command] if room else command
        env["SINEW_HAS_ROOM"] = "yes"
    try:
        return subprocess.run([str(part) for part in command], env=env, cwd=more.pop("cwd", ROOT), text=True, **more)
    except FileNotFoundError as gone:
        stop(f"there is no {gone.filename}. Put it on your PATH or write its place into local.env, see local.env.example.")


def packages():
    found = [path.parent for path in ROOT.glob("*/marrow.blood")] + [path.parent for path in ROOT.glob("live/mods/*/marrow.blood")]
    return {path.name: path for path in found}


def versions():
    """Marrow moves on every day. When it is for another Minecraft, this names the files to change."""
    marrow, found = release(), []
    for name, folder in packages().items():
        if f'mc: ["{marrow["mc"]}"]' not in (folder / "marrow.blood").read_text():
            found.append(f"Marrow {marrow['version']} is for Minecraft {marrow['mc']}, {name}/marrow.blood names another one")
    return found


def stage(names, folder, edits=(), alone=False):
    """Copies the library and the mods into one folder without tests, the way `marrow fuse` wants them.

    A name with a dot, such as `cookbook.echo`, is a single script from any file of that folder. It gets the frame of the lumberjack."""
    shutil.rmtree(folder, ignore_errors=True)
    known = packages()
    for name in ["sinew", *names]:
        package, _, script = name.partition(".")
        if script:
            files = {path.name: path.read_text() for path in (ROOT / package).glob("*.blood") if path.name != "package.blood" and not path.name.endswith("tests.blood")}
            if not any(f"pub fn {script}(" in text for text in files.values()):
                stop(f"no file in {package}/ has a script called {script}")
            frame(folder / script, script)
            (folder / script / "lib.blood").unlink()
            for file, text in files.items():
                (folder / script / file).write_text(text.replace(f"namespace {package}\n", f"namespace {script}\n"))
            change(folder / script / "hooks.blood", "script(mut bot)", f"{script}(mut bot)")
            continue
        if name not in known:
            stop(f"there is no mod called {name}, these exist: {', '.join(sorted(known))}")
        shutil.copytree(known[name], folder / name, ignore=shutil.ignore_patterns("*tests.blood"))
        manifest = folder / name / "package.blood"
        manifest.write_text(manifest.read_text().replace(f"live/mods/{name}/", f"{name}/"))
    if alone:
        change(folder / "sinew/play.blood", "pub alone: bool = false", "pub alone: bool = true")
    for file, old, new in edits:
        change(folder / file, old, new)
    return folder


def only(names):
    """Two mods do not know of each other, so two scripts in two mods would both move the player."""
    if len(names) > 1:
        stop("one pack holds one mod. To have several scripts in the game, give each its own line and key in hooks.blood, see the readme.")
    return names


def frame(folder, name):
    """Makes a new mod with everything a script needs around it. The lumberjack is the pattern."""
    shutil.copytree(ROOT / "lumberjack", folder, ignore=shutil.ignore_patterns("*tests.blood"))
    for path in folder.glob("*.blood"):
        path.write_text(path.read_text().replace("lumberjack", name).replace("Lumberjack", title(name)))
    change(folder / "marrow.blood", f'id: "{name}"', f'id: "{name.replace("_", "-")}"')


def title(name):
    return name.replace("_", " ").capitalize()


def change(path, old, new):
    text = path.read_text()
    if old not in text:
        stop(f"{path.name} does not contain {old!r}")
    path.write_text(text.replace(old, new))


def fingerprint(folder):
    chosen = environment()
    digest = hashlib.sha256(" ".join([release()["version"], chosen.get("BLOOD_TOOLCHAIN", ""), chosen.get("BLOOD_STD_STORE", "")]).encode())
    for path in sorted(folder.rglob("*.blood")):
        digest.update(str(path.relative_to(folder)).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def fuse(folder, out):
    out = Path(out).absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    mark = out.with_suffix(".inputs")
    print_of = fingerprint(folder)
    if out.exists() and mark.exists() and mark.read_text() == print_of:
        return out
    command = marrow("fuse", "--compile", folder, "-o", out, "--mc", release()["mc"], "--sdk", SDK, "--db", WORK / "fuse")
    done = run(command, 4, capture_output=True)
    if done.returncode or not out.exists():
        stop(f"marrow fuse failed\n{(done.stdout + done.stderr)[-6000:]}")
    mark.write_text(print_of)
    return out


def reload(folder, game):
    """Compiles a folder of mods and loads it into a running game."""
    return run(marrow("dev", folder, "--game-dir", Path(game).absolute(), "--sdk", SDK, "--db", WORK / "fuse", "--once"), capture_output=True, cwd=WORK)


def signature(line):
    depth, at = 0, line.index("(")
    for at in range(at, len(line)):
        depth += (line[at] == "(") - (line[at] == ")")
        if depth == 0:
            break
    rest = line[at + 1:]
    body = re.search(r"(?<!needs)(?<!fails) \{", rest)
    return (line[: at + 1] + (rest[: body.start()] if body else rest)).rstrip()


def surface():
    out = []
    for path in sorted((ROOT / "sinew").glob("*.blood")):
        if path.name.endswith("tests.blood") or path.name in ("package.blood", "marrow.blood"):
            continue
        found, block = [], False
        for line in path.read_text().splitlines():
            if block:
                if line.strip() and not line.strip().startswith(("///", "priv ")):
                    found.append(line.rstrip())
                block = not line.startswith("}")
            elif re.match(r"pub (linear )?fn ", line):
                found.append(signature(line))
            elif re.match(r"pub (const|trait|service|layer) ", line):
                found.append(line.rstrip() if line.startswith(("pub const", "pub trait")) else re.split(r"(?<!needs) \{", line)[0])
            elif re.match(r"pub (struct|enum) ", line):
                found.append(line.rstrip())
                block = not line.rstrip().endswith("}")
            elif re.match(r"impl ", line):
                found.append(line.split(" {")[0])
        if found:
            out += [f"{path.stem}:", *found, ""]
    return "\n".join(out)
