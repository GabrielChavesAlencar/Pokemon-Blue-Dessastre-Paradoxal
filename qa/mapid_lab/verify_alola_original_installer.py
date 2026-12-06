"""Exercise the original installer on GitHub only; inspect Alola as a detached proposal."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mapid_windows import deployment as d
from verify_mapid_phase3 import run_setup,verify_current

REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/qa/mapid-alola-original-installer"
OVERLAY="d9a173eb5ed4bf1f488c90e64972599fdd9494bc"
MARKER="MAPID_ALOLA_ORIGINAL_INSTALLER_ADMISSION_OK"


def identify_git(path):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(path),"rev-parse","--verify","HEAD"],
                                   text=True,timeout=20).strip()


def main(exe, pkg_dir):
    d.need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
           os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_REPOSITORY")==REPO and
           os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("GITHUB_REF")==BRANCH and
           os.getenv("BLUE_MAPID_ALOLA_HOSTED_ADMISSION")=="1","dedicated hosted Windows only")
    revision=os.environ["GITHUB_SHA"]
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    dep=d.all_parents(Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment")
    owner_cache=d.all_parents(Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabSetupCache")
    org=[d.all_parents(Path(os.environ[n])/"Blue MapID Lab") for n in ("LOCALAPPDATA","APPDATA")]
    d.need(re.fullmatch(r"[a-f0-9]{40}",revision) is not None and
           identify_git(ROOT)==revision and pkg_dir.resolve(strict=True)==ROOT/"overlay-audit" and
           identify_git(pkg_dir)==OVERLAY and exe.resolve(strict=True)==temp/"Blue-MapID-Lab-Alola-QA.exe" and
           not any(os.path.lexists(x) for x in (dep,owner_cache,*org)),"unexpected recipe, evidence source or existing profile")
    receipt=temp/"alola-original-installer-report.json"
    d.need(not os.path.lexists(receipt),"unexpected stale report")
    notes=run_setup(exe,"--install")
    d.need("MAPID_SETUP_PHYSICAL_PORTABLE_READY maps=991 connections=110" in notes,
           "original installer did not compile its 991-map game")
    original=verify_current(dep,revision)
    state=(dep/"state.json").read_bytes()
    compiled=d.all_parents(dep/"versions"/revision/"runtime").resolve(strict=True)
    d.need(not any(p.exists() and any(p.rglob("*.rxdata")) for p in org),"unexpected save in fresh disposable profile")
    code="""
import json,sys
from pathlib import Path
from alola_compiled_overlay_admission import inspect
files,receipt=inspect(Path(sys.argv[1]))
assert sorted(files)==["Data/Map6012.rxdata","Data/Map6036.rxdata","Data/Map6037.rxdata","Data/MapInfos.rxdata"]
print(json.dumps(receipt,sort_keys=True))
"""
    env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ("TOKEN","SECRET"))}
    env["PYTHONPATH"]=os.pathsep.join(str(pkg_dir/x) for x in (".","qa/mapid_lab","scripts/regions"))
    run=subprocess.run([sys.executable,"-B","-c",code,str(compiled)],cwd=pkg_dir,env=env,check=True,
                       capture_output=True,text=True,encoding="utf-8",timeout=120)
    audit=json.loads(run.stdout)
    d.need(audit=={"input_maps":991,"proposal_maps":994,"proposed_ids":[6012,6036,6037],
                   "properties_unchanged":5,"existing_maps_unchanged":991,"native":False,
                   "files_written":0,"title_changed":False,"installed":False},
           "admission receipt is not the expected read-only report")
    d.need((dep/"state.json").read_bytes()==state and verify_current(dep,revision)==original and
           not any(p.exists() and any(p.rglob("*.rxdata")) for p in org),
           "the original pointer, inventory or empty profiles changed")
    audit.update(marker=MARKER,approved_test_revision=revision,base_installed_in_hosted_qa=True,
                 alola_installed=False,gameplay_attempted=False,normal_audio_verified=False)
    with receipt.open("x",encoding="utf8") as out:
        json.dump(audit,out,sort_keys=True)
    print(MARKER,json.dumps(audit,sort_keys=True),flush=True)


if __name__=="__main__":
    main(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
