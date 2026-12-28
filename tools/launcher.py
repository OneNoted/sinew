import json
import os
import shlex
import shutil
from pathlib import Path

import common

SETTINGS = {"ApplicationTheme": "system", "IconTheme": "pe_colored", "Language": "en_US", "AutomaticJavaDownload": "false",
            "AutomaticJavaSwitch": "false", "UserAskedAboutAutomaticJavaDownload": "true", "IgnoreJavaWizard": "true",
            "ShowConsole": "false", "ShowConsoleOnError": "false", "LowMemWarning": "false"}


def ini(path, values):
    path.write_text("[General]\nConfigVersion=1.3\n" + "".join(f"{key}={value}\n" for key, value in values.items()))


def linked(place, target):
    place.unlink(missing_ok=True)
    place.symlink_to(target)


def home(account):
    folder = common.WORK / ("launcher" + (f"-{account}" if account else ""))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def prepare(folder, account, java, flags, memory, size):
    """Writes a PrismLauncher folder with one instance. The accounts stay in the file of the owner's own launcher."""
    base = home(account)
    accounts = common.need("SINEW_ACCOUNTS", "the accounts.json of PrismLauncher", "~/.local/share/PrismLauncher/accounts.json")
    linked(base / "accounts.json", accounts)
    linked(base / "assets", common.need("SINEW_MINECRAFT", "a folder with versions/ and assets/ of Minecraft") / "assets")
    ini(base / "prismlauncher.cfg", {**SETTINGS, "JavaPath": java})
    instance = base / "instances/sinew"
    shutil.rmtree(instance, ignore_errors=True)
    instance.mkdir(parents=True)
    linked(instance / "minecraft", folder / "game")
    version = common.release()["mc"]
    (instance / "mmc-pack.json").write_text(json.dumps(
        {"components": [{"important": True, "uid": "net.minecraft", "version": version}], "formatVersion": 1}))
    line = shlex.join(map(str, flags)).replace("\\", "\\\\").replace('"', '\\"')
    ini(instance / "instance.cfg", {
        "InstanceType": "OneSix", "name": "sinew", "OverrideJavaLocation": "true", "JavaPath": java, "IgnoreJavaCompatibility": "true",
        "OverrideMemory": "true", "MinMemAlloc": memory[0], "MaxMemAlloc": memory[1], "OverrideJavaArgs": "true", "JvmArgs": f'"{line}"',
        "OverrideWindow": "true", "LaunchMaximized": "false", "MinecraftWinWidth": size[0], "MinecraftWinHeight": size[1]})
    return [common.setting("SINEW_LAUNCHER", "prismlauncher"), "--dir", base, "--launch", "sinew", *(["--profile", account] if account else [])]
