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
from windows_title_evidence import ART_SHA256
from native_modular_title import verify_modular_package


ALIAS = "QA-Native-Title"
MARKER = "MAPID_W07B2A_WINDOWS_NATIVE_MODULAR_TITLE_RENDERED_OK"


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
    title=runtime/"Graphics"/"Titles"/"title.png"
    need(sha(file_bytes(original))==SCRIPT_SHA and sha(file_bytes(title))==ART_SHA256 and
         not os.path.lexists(runtime/"BlueMapIDObserver.rb"),"stock scripts, title or preload evidence differs")
    art=intro_preflight(runtime)
    active=verify_modular_package(runtime)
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
                   "original_scripts":SCRIPT_SHA,"title_png":ART_SHA256,"intro_assets":art,"active_modular_title":active,
                   "org":ORG,"app":ALIAS,"renderer":mesa_hashes},out)
    print("W07b2a staged original Main and pinned active MODTS title; no preload or proof yet")


if __name__=="__main__":
    need(len(sys.argv)==3,"expected only isolated title install and Mesa roots")
    stage(*(Path(p) for p in sys.argv[1:]))
