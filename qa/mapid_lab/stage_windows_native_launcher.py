"""Stage production-style mkxp identity and an observation-only CI input hook."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from crash_recovery import file_bytes, is_dir, no_link
from windows_boot import DONOR, SCRIPT_SHA, need
from server.ruby_marshal import loads, text


ORG = "Blue-MapID-Lab"
APP = "QA-Native-Isolated"
MARKER = "MAPID_W07B2_WINDOWS_NORMAL_NATIVE_STARTUP_SAVE_OK"


def sha(b):
    return hashlib.sha256(b).hexdigest()



# Exact five assets referenced by the pinned donor Scene_Intro UI and System
# title BGM. A missing checkout file is distinct from a native decoder fault.
INTRO_ASSETS = {
    "Graphics/Titles/splash1.png": "fc0a8e2d7a52ada9abb5c6a02efd877592591c5d",
    "Graphics/Titles/splash2.png": "6515080bf03ca5445e7818a4a2060401d8c4ce4c",
    "Graphics/Titles/title.png": "5724f3156a1e5fe4a9420864cdcc4559b0759872",
    "Graphics/Titles/start.png": "94e6410ab09f9aaaf38128f813fb3677e59f6038",
    "Audio/BGM/Title.ogg": "1f7e8360e3c242e3d31d1afa9a30ced26ec8ae1a",
}


def intro_preflight(game):
    system = loads(file_bytes(game/"Data"/"System.rxdata")).attrs
    need(text(system["@title_bgm"].attrs["@name"]) == "Title", "pinned title audio changed")
    result = {}
    for relative, expected in INTRO_ASSETS.items():
        data = file_bytes(game/relative)
        header = b"\x89PNG\r\n\x1a\n" if relative.endswith(".png") else b"OggS"
        need(data.startswith(header), f"pinned intro media container invalid: {relative}")
        found = hashlib.sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()
        need(found == expected, f"pinned intro media bytes differ: {relative}")
        result[relative] = found
    return result


def configuration(source):
    # Keep the donor's JSON-with-comments and binding/renderer settings intact.
    # The anchored keys must never already be live elsewhere in this file.
    for key in ("dataPathOrg", "dataPathApp", "preloadScript", "execName", "gameFolder"):
        need(not re.search(r'^\s*"'+key+r'"\s*:', source, re.M), f"unexpected active donor setting: {key}")
    shown = re.compile(r'^(\s*)"windowTitle"\s*:\s*"Pokémon Essentials v21\.1",(\r?\n)', re.M)
    config, count = shown.subn(lambda m: (
        m[1]+f'"windowTitle": "Blue MapID Lab",{m[2]}'
        f'    "dataPathOrg": "{ORG}",{m[2]}'
        f'    "dataPathApp": "{APP}",{m[2]}'
        f'    "preloadScript": ["BlueMapIDObserver.rb"],{m[2]}'
    ), source)
    need(count == 1, "stock display configuration differs")
    return config


def stage(install, mesa):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_TEMP"),
         "W07b2 isolated hosted Windows only")
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    install, mesa = install.resolve(strict=True), mesa.resolve(strict=True)
    need(install == runner/"w07b2-install"/"Blue-MapID-Lab" and mesa == runner/"blue-mapid-mesa" and
         is_dir(install) and is_dir(mesa), "unexpected W07b2 stage paths")
    game = install/"runtime"
    need(is_dir(game) and subprocess.check_output(["git", "-C", str(game), "rev-parse", "HEAD"],
         text=True).strip()==DONOR, "donor not pinned")
    config = game/"mkxp.json"
    observer = game/"BlueMapIDObserver.rb"
    need(not os.path.lexists(observer), "observer path already occupied")
    need(sha(file_bytes(game/"Data"/"Scripts.rxdata")) == SCRIPT_SHA, "cannot use patched game Main for W07b2")
    need(not os.path.lexists(install/"Blue-MapID-Lab.exe"), "launcher path already occupied")
    intro = intro_preflight(game)
    config.write_text(configuration(file_bytes(config).decode("utf-8-sig")), encoding="utf-8", newline="\n")
    observer.write_bytes(Path(__file__).with_name("windows_launcher_observer.rb").read_bytes())
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        src = mesa/"x64"/name
        if src.is_file() and no_link(src):
            (game/name).write_bytes(src.read_bytes())
    need((game/"opengl32.dll").is_file(), "verified renderer missing")
    result = {"runtime": sha(file_bytes(game/"Game.exe")), "configuration": sha(file_bytes(config)),
              "unchanged_native_scripts": SCRIPT_SHA, "observer": sha(file_bytes(observer)),
              "verified_stock_intro_assets": intro}
    with (install/"native-stage.json").open("x", encoding="utf-8") as receipt:
        json.dump(result, receipt)
    print("W07b2 stage prepared with all 5 original intro assets; native startup is not yet proved")


if __name__ == "__main__":
    need(len(sys.argv) == 3, "expected only the W07b2 runtime and Mesa roots")
    stage(*(Path(p) for p in sys.argv[1:]))
