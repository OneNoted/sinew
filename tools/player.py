import os
import re
import shutil

import common

FACTS = common.ROOT / ".work/facts.bin"


def near_copy(old, new):
    try:
        os.link(old, new)
    except OSError:
        shutil.copy2(old, new)


def build(script):
    folder = common.WORK / "light" / script / "mods"
    if not FACTS.exists():
        common.run([common.ROOT / "tools/facts"], check=True)
    common.stage([script], folder, alone=True)
    name = script.rpartition(".")[2]
    shutil.copytree(common.ROOT / "swarm", folder / "swarm", ignore=shutil.ignore_patterns("*tests.blood"))
    hooks = (folder / name / "hooks.blood").read_text()
    starts = re.search(r"sinew\.play\((.*?)\)\s*\{\s*bot\s*=>\s*try (\w+)\(mut bot\)", hooks, re.S)
    if not starts:
        common.stop(f"{script} has no line in hooks.blood that starts a script")
    common.change(folder / "swarm/own.blood", 'bot.log("tools/light puts a script here")?', f"{name}.{starts[2]}(mut bot)?")
    rules = re.search(r"rules: (sinew\.Rules \{[^}]*\})", starts[1])
    if rules:
        common.change(folder / "swarm/own.blood", "-> sinew.Rules { sinew.Rules {} }", f"-> sinew.Rules {{ {rules[1]} }}")
    common.change(folder / "swarm/own.blood", 'TITLE: str = "own"', f'TITLE: str = "{common.title(name)}"')
    common.change(folder / "swarm/package.blood", '        Dep { name: "sinew", caps: [] },\n', f'        Dep {{ name: "sinew", caps: [] }},\n        Dep {{ name: "{name}", caps: [] }},\n')
    shared = [line for line in (common.ROOT / "workspace.blood").read_text().splitlines() if '"sdk/' in line]
    for line in shared:
        place = line.strip(' ",')
        shutil.copytree(common.ROOT / place, folder / place, copy_function=near_copy)
    (folder / "workspace.blood").write_text("\n".join(["Workspace {", "    members: [", f'        "sinew", "swarm", "{name}",', *shared, "    ]", "}", ""]))
    binary = folder.with_name("player")
    if common.run(common.blood("build", "swarm.main", "-o", binary, db=f"light/{script}/db"), 4, cwd=folder).returncode:
        common.stop("the script could not be built")
    return binary
