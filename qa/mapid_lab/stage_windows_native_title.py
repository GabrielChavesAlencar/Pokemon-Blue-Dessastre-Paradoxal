"""Package original boot with only normal mkxp application identity settings."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from crash_recovery import file_bytes, is_dir, no_link
from stage_windows_native_launcher import configuration, intro_preflight, ORG
from windows_boot import DONOR, SCRIPT_SHA, need
from windows_title_evidence import LOGO_SHA256


ALIAS = "QA-Native-Title"
MARKER = "MAPID_W07B2A_WINDOWS_STOCK_TITLE_RENDERED_OK"
TITLE_PLUGIN = "Plugins/Modular Title Screen v21"
TITLE_SCRIPTS = {
    "Config.rb": "b9a468730acad0ebc3871309419a65c2bef5dd5f825c987f264f8c80ea6454c5",
    "[000] Scripts/Scene Intro.rb": "7c302e6de0f4cdd057eb7a2f58ab32c09b04a0242e4a49b17dbfdf12cfb0951c",
    "[000] Scripts/Logo.rb": "71da87e7b2e7eb8bbecf728a7b0b33377bb3f09dfbf0d27f927a422fe30d1e14",
    "[000] Scripts/Main Class.rb": "f4102e8dfdd6cca81384d81a4f9704c25689d2a7eecabafa95cdfd7c46ef415f",
    "[000] Scripts/Intro Animation.rb": "6e60b04e77f018a4a151df950feb1e14de403738f12f6f356d13ea5b6f1f94c2",
}


def stock_title_config(source):
    # Reuse the previous strict vendor-config verifier; remove the observer
    # snippet before writing anything. No test Ruby or startup flag remains.
    configured = configuration(source)
    result, count=re.subn(r'^    "preloadScript": \["BlueMapIDObserver\.rb"\],\r?\n',"",configured,flags=re.M)
    need(count==1,"could not confirm no stock observer")
    result,n=re.subn(r'^    "dataPathApp": "QA-Native-Isolated",',f'    "dataPathApp": "{ALIAS}",',result,flags=re.M)
    need(n==1 and not re.search(r'^\s*"(preloadScript|debugMode|execName|gameFolder)"\s*:',result,re.M),
         "non-regular bootstrap configuration refused")
    return result


def sha(data):
    return hashlib.sha256(data).hexdigest()


def title_sources(runtime):
    observed = {rel: sha(file_bytes(runtime/rel)) for rel in LOGO_SHA256}
    need(observed == LOGO_SHA256, "the original modular-title logo images changed")
    for name, expected in TITLE_SCRIPTS.items():
        relative = f"{TITLE_PLUGIN}/{name}"
        observed[relative] = sha(file_bytes(runtime/relative).replace(b"\r\n", b"\n"))
        need(observed[relative] == expected, "the pinned modular-title script changed: " + name)
    return observed


def stage(install, mesa):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_TEMP"),
         "isolated hosted Windows only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    install,mesa=install.resolve(strict=True),mesa.resolve(strict=True)
    need(install==root/"w07b2a-install"/"Blue-MapID-Lab" and mesa==root/"blue-mapid-mesa" and
         is_dir(install) and is_dir(mesa),"unexpected stock title stage")
    runtime=install/"runtime"
    need(is_dir(runtime) and subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==DONOR,
         "stock donor revision mismatch")
    original=runtime/"Data"/"Scripts.rxdata"
    executable=runtime/"Game.exe"
    config=runtime/"mkxp.json"
    need(sha(file_bytes(original))==SCRIPT_SHA and
         not os.path.lexists(runtime/"BlueMapIDObserver.rb"),"stock scripts, title or preload evidence differs")
    art=intro_preflight(runtime)
    title=title_sources(runtime)
    config.write_text(stock_title_config(file_bytes(config).decode("utf-8-sig")),encoding="utf-8",newline="\n")
    mesa_hashes={}
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=mesa/"x64"/name
        if src.is_file() and no_link(src):
            data=file_bytes(src)
            (runtime/name).write_bytes(data)
            mesa_hashes[name]=sha(data)
    need("opengl32.dll" in mesa_hashes,"pinned Mesa renderer not staged")
    with (install/"native-title-stage.json").open("x",encoding="utf-8") as out:
        json.dump({"runtime":sha(file_bytes(executable)),"configuration":sha(file_bytes(config)),
                   "original_scripts":SCRIPT_SHA,"title_sources":title,"intro_assets":art,
                   "org":ORG,"app":ALIAS,"renderer":mesa_hashes},out)
    print("W07b2a staged original Main and pinned stock title; no preload or proof yet")


if __name__=="__main__":
    need(len(sys.argv)==3,"expected only isolated title install and Mesa roots")
    stage(*(Path(p) for p in sys.argv[1:]))
