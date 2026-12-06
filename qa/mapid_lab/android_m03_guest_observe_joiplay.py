"""Inspect the signed JoiPlay launcher in the disposable preview guest.

Launch only the exported normal launcher. Do not click through storage,
network, account, permission, terms or installation dialogs. The exported
report contains only scoped UI control labels; never APKs or game files.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

APP = "cyou.joiplay.joiplay"
RPG = "cyou.joiplay.runtime.rpgmaker"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-m03-source-bootstrap"
SERIAL = "emulator-5556"
ANDROID_UI = {"com.android.permissioncontroller", "com.android.systemui", "com.android.documentsui",
              "com.google.android.permissioncontroller", "com.google.android.documentsui", "android"}

def need(ok, message):
    if not ok:
        raise ValueError(message)

def inspect(adb):
    def cmd(*args, timeout=20):
        return subprocess.check_output([str(adb), "-s", SERIAL, *args], timeout=timeout,
                                       stderr=subprocess.STDOUT).decode("utf-8", "replace").strip()
    need(cmd("shell", "getprop", "ro.kernel.qemu") == "1" and
         cmd("shell", "getprop", "sys.boot_completed") == "1", "not the verified disposable guest")
    installed = cmd("shell", "pm", "list", "packages", "-3").splitlines()
    need(sorted(installed) == sorted(["package:"+APP, "package:"+RPG]), "guest app scope changed")
    found = cmd("shell", "cmd", "package", "resolve-activity", "--brief", "-a", "android.intent.action.MAIN",
                "-c", "android.intent.category.LAUNCHER", APP).splitlines()
    expected = re.compile(re.escape(APP) + r"/[.$A-Za-z0-9_]+")
    matches = [line.strip() for line in found if expected.fullmatch(line.strip())]
    need(len(matches) == 1, "official launcher component unresolved")
    component = matches[0]
    result = cmd("shell", "am", "start", "-W", "-a", "android.intent.action.MAIN",
                 "-c", "android.intent.category.LAUNCHER", "-n", component, timeout=25)
    need(re.search(r"(?m)^Status: ok\b", result) is not None, "JoiPlay launcher did not start normally")
    path = "/data/local/tmp/mapid-m03-joiplay-first.xml"
    cmd("shell", "test", "!", "-e", path)
    ui = None
    for _ in range(4):
        time.sleep(2)
        try:
            cmd("shell", "uiautomator", "dump", path, timeout=18)
            raw = cmd("shell", "cat", path, timeout=6)
            need(len(raw) < 300_000 and raw.startswith("<?xml") and "<!DOCTYPE" not in raw,
                 "unsupported UI dump")
            ui = ET.fromstring(raw)
            if any(n.attrib.get("package") in ({APP} | ANDROID_UI) for n in ui.iter("node")):
                break
        except (subprocess.SubprocessError, ET.ParseError):
            pass
    need(ui is not None, "JoiPlay launch returned without an inspectable screen")
    shown = []
    for node in ui.iter("node"):
        package = node.attrib.get("package")
        if package not in ({APP} | ANDROID_UI):
            continue
        label = node.attrib.get("text") or node.attrib.get("content-desc") or ""
        identity = node.attrib.get("resource-id") or ""
        if not label and not identity:
            continue
        shown.append({"package": package, "id": identity[:160], "label": label[:140]})
    need(shown, "JoiPlay launch UI not visible")
    top = cmd("shell", "dumpsys", "activity", "activities")
    foreground = next((line.strip() for line in top.splitlines()
                       if ("mResumedActivity" in line or "topResumedActivity" in line)
                       and any(p + "/" in line for p in ({APP} | ANDROID_UI))), None)
    need(foreground is not None, "JoiPlay or its Android dialog is not resumed")
    print("M03_JOIPLAY_LAUNCHER_OBSERVED game_launched=false input_actions=0", flush=True)
    print(json.dumps({"component": component, "foreground": foreground[:220],
                      "controls": shown[:45]}, ensure_ascii=True), flush=True)

if __name__ == "__main__":
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH and
         os.getenv("RUNNER_OS") == "Linux" and len(sys.argv) == 2, "disposable runner required")
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    adb = Path(sys.argv[1]).resolve(strict=True)
    need(adb == (sdk/"platform-tools/adb").resolve(strict=True), "official host adb expected")
    inspect(adb)
