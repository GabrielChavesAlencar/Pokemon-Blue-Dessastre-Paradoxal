"""Hosted-only assembly with the unchanged pinned Windows recipe; no install/export."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

PIN="424a6226e14617e2dd89a07e9b03bf44ef75b9bf"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/qa/mapid-alola-compiled-overlay-admission"
MARKER="MAPID_ALOLA_AUTHENTIC_WINDOWS_991_ADMISSION_OK"
ROOT=Path(__file__).resolve().parents[2]


def need(ok,why):
    if not ok:
        raise RuntimeError(why)


def main():
    import alola_compiled_overlay_admission as overlay
    need(os.name=="nt" and os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")==BRANCH,
         "requires the dedicated hosted runner, not a user installation")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    parent=ROOT/"recipe-alola-qa"
    project=(parent/"project").resolve(strict=True)
    scratch=(parent/"scratch").resolve(strict=True)
    seven=(parent/"x64/7za.exe").resolve(strict=True)
    python=(parent/"python/python.exe").resolve(strict=True)
    git=(parent/"git/cmd/git.exe").resolve(strict=True)
    mesa=(parent/"mesa").resolve(strict=True)
    prefix=Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment"
    need(project==parent/"project" and scratch==parent/"scratch" and not any(scratch.iterdir())
         and not prefix.exists(),"refuse an existing installer, working tree or source scratch")
    system_git=shutil.which("git")
    need(system_git and Path(system_git).resolve()==git,"pinned MinGit must be selected")
    actual=subprocess.check_output([str(git),"--no-replace-objects","-C",str(project),"rev-parse","HEAD"],
                                   text=True,timeout=15).strip()
    need(actual==PIN,"unchanged assembly source pin not found")
    for f in (project/"game",project/".blue-work",project/"kalos-provenance"):
        need(not os.path.lexists(f),"pinned input folder occupied")
    token=secrets.token_hex(12)
    marker=temp/"blue-mapid-alola-991-build-input.json"
    receipt=temp/"blue-mapid-alola-991-admission.json"
    need(not os.path.lexists(marker) and not os.path.lexists(receipt),"fresh proof files required")
    child=("""
from pathlib import Path
import json, sys
from scripts.mapid_windows.acquire_inputs import acquire_inputs
from scripts.mapid_windows.stage_checkout import stage_recipe
from scripts.mapid_windows.physical_prologue_release import prepare
scratch,seven,git,mesa,where = (Path(v).resolve() for v in sys.argv[1:6])
archive=acquire_inputs(scratch,seven,git)
stage_recipe(scratch,seven,portable=True,johto_archive=archive)
game=prepare(scratch,seven,archive,mesa=mesa)
with where.open("x",encoding="utf8") as f:
    json.dump({"nonce":sys.argv[6],"scratch_runtime":str(game.resolve())},f)
""")
    env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ("SECRET","TOKEN"))
         and k not in {"PYTHONHOME","GIT_DIR","GIT_WORK_TREE","PYTHONPATH"}}
    env["PYTHONPATH"]=os.pathsep.join(map(str,(project,project/"scripts/regions",project/"qa/mapid_lab")))
    subprocess.run([str(python),"-B","-c",child,*map(str,(scratch,seven,git,mesa,marker)),token],
                   cwd=project,env=env,check=True,timeout=3300)
    proof=json.loads(marker.read_bytes())
    game=(project/".blue-work/kanto-mapid-reindexed-182").resolve(strict=True)
    need(proof=={"nonce":token,"scratch_runtime":str(game)} and not prefix.exists(),
         "runtime was not the sole compiled scratch candidate")
    files, audit=overlay.inspect(game)
    need(set(files)=={"Data/MapInfos.rxdata","Data/Map6012.rxdata","Data/Map6036.rxdata","Data/Map6037.rxdata"}
         and audit["input_maps"]==991 and audit["proposal_maps"]==994
         and audit["existing_maps_unchanged"]==991 and audit["files_written"]==0
         and audit["properties_unchanged"]==5 and audit["title_changed"] is False
         and audit["installed"] is False and not prefix.exists(),
         "Alola archive admission must remain read-only and expose no starts")
    audit.update(marker=MARKER,recipe=PIN,gameplay_tested=False,normal_audio_tested=False)
    with receipt.open("x",encoding="utf8") as f:
        json.dump(audit,f,sort_keys=True)
    print(MARKER,json.dumps(audit,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
