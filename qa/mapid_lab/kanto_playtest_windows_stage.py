"""Use the exact physical recipe in a disposable hosted worktree, never a user install."""
import os
from pathlib import Path
import subprocess
import sys

REF = "refs/heads/qa/mapid-kanto-route-load-native"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BASE = "424a6226e14617e2dd89a07e9b03bf44ef75b9bf"
MESA_SHA = "da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def build(project, tmp, git, mesa, revision):
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_OS")=="Windows" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("GITHUB_REF")==REF and os.getenv("GITHUB_REPOSITORY")==REPO and
            os.getenv("BLUE_MAPID_KANTO_PLAYTEST_AUTHORIZED")=="1",
            "this is a specifically authorized disposable hosted Windows recipe")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    package=root/"kqa"
    candidate=os.environ["GITHUB_SHA"]
    require(revision in (BASE,candidate) and candidate!=BASE, "unexpected A/B revision")
    cache=package/"BlueMapIDLabSetupCache"
    area=cache/("recipe-a" if revision==BASE else "recipe-b")
    require(Path.cwd().resolve(strict=True)==project==area/"project" and tmp==area/"scratch" and
            mesa==package/"mesa" and git==package/"tools/git/cmd/git.exe" and git.is_file(),
            "unexpected workspace, renderer or tools")
    active=subprocess.check_output([str(git),"-C",str(project),"rev-parse","HEAD"],text=True,timeout=30)
    require(active.strip()==revision, "disposable checkout revision mismatch")
    for path in (project,tmp,area,package,mesa,git):
        require(path.resolve(strict=True)==path and not path.is_symlink() and not os.path.isjunction(path),
                "redirected hosted recipe component")
    status=subprocess.check_output([str(git),"-C",str(project),"status","--short","--untracked-files=no"],
                                   text=True,timeout=60)
    require(not status.strip(),"tracked recipe files differ")
    sys.path[:0]=[str(project),str(project/"qa/mapid_lab"),str(project/"scripts/regions")]
    from scripts.mapid_windows import deployment as d
    from scripts.mapid_windows.acquire_inputs import acquire_inputs
    from scripts.mapid_windows.stage_checkout import stage_recipe
    from scripts.mapid_windows.physical_prologue_release import prepare
    from scripts.mapid_windows.install_prepared import install_built
    seven=d.all_parents(area/"x64/7za.exe")
    archived=d.all_parents(package/"mesa.7z")
    require(d.digest(archived)==MESA_SHA,"official Mesa archive pin changed")
    owner=d.all_parents(cache/".blue-mapid-setup-owner")
    require(owner.is_file() and owner.read_bytes()==b"blue-mapid-lab-setup-cache-v1",
            "missing exact portable setup cache ownership marker")
    archive_cache=d.all_parents(cache/"source-archives")
    archive_cache.mkdir(exist_ok=True)
    deploy=d.all_parents(package/"deployment")
    require((revision==BASE)==(not os.path.lexists(deploy)), "baseline must precede the candidate")
    if revision!=BASE:
        state=d.read_state(deploy)
        require(state["current"]["revision"]==BASE and state["previous"] is None,
                "baseline was not the first sealed runtime")
        d.verify(deploy/"versions"/BASE,BASE,state["current"]["manifest_sha256"])
    from scripts.mapid_windows.johto_verified_bgm import preflight as preflight_johto_audio
    preflight_johto_audio(tmp)
    print("MAPID_KANTO_DISPOSABLE_SETUP_OWNERSHIP_OK",revision,flush=True)
    inputs=acquire_inputs(tmp,seven,git,archive_cache=archive_cache)
    stage_recipe(tmp,seven,portable=True,johto_archive=inputs)
    runtime=prepare(tmp,seven,inputs,mesa=mesa)
    path,_=install_built(runtime,deploy,revision)
    state=d.read_state(deploy)
    require(path==deploy/"versions"/revision/"runtime" and state["current"]["revision"]==revision,
            "compiled runtime was not sealed in the disposable QA deployment")
    d.verify(path.parent,revision,state["current"]["manifest_sha256"])
    print("MAPID_KANTO_HOSTED_RECIPE_READY",revision,"setup_exe_tested=0 release=0",flush=True)


if __name__=="__main__":
    if len(sys.argv)!=6:
        raise SystemExit("usage: kanto_playtest_windows_stage.py PROJECT SCRATCH GIT MESA REVISION")
    build(*(Path(p).resolve(strict=True) for p in sys.argv[1:5]),sys.argv[5])
