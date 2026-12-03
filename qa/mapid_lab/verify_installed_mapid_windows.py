"""Verify clean launcher startup, then Continue with an isolated temporary witness."""
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from kanto_reindexed_continue import MARKER as CONTINUE, inject, prove_continue
from scripts.mapid_windows import deployment as d
from windows_owned_job import OwnedWindowsJob, windows_for


def smoke(exe, game, tmp, revision):
    profile=tmp/"blue-mapid-clean-play"
    profile.mkdir()
    env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET","PASSWORD"))}
    # The Windows runner is disposable. Keep its original known-folder
    # environment intact: --play must resolve the same LocalAppData as --install.
    # No profile on the user's computer is accessed by this workflow.
    for key in ("APPDATA","LOCALAPPDATA"):
        app=Path(env[key])/"Blue MapID Lab"/"Windows Isolado"
        d.need(not app.exists(),"the hosted play profile was not fresh")
    env.update(GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    log=profile/"launch.log"
    with log.open("xb") as out, OwnedWindowsJob() as job:
        parent=job.start(exe,tmp,env,out,("--play",))
        try:
            deadline=time.monotonic()+70
            child=None
            stable=0
            while time.monotonic()<deadline:
                content=log.read_text(encoding="utf8",errors="replace")
                match=re.search(r"^MAPID_SETUP_GAME_STARTED pid=([1-9][0-9]+) revision="+revision+r"\s*$",content,re.M)
                if match:
                    child=int(match[1])
                    d.need(child!=parent and child in job.pids(),"launcher did not produce an owned live game")
                    windows=windows_for({child})
                    d.need(not any(x["type"]=="dialog" for x in windows),"native engine showed an error dialog")
                    stable=stable+1 if any(x["type"]=="SDL game window" for x in windows) else 0
                    if stable>=12 and job.poll(0)==0:
                        return
                elif job.poll(0) not in (None,0):
                    raise RuntimeError("MapID launcher failed before opening: "+content[-2000:])
                time.sleep(.25)
            raise RuntimeError("installed game did not open an owned SDL window: "+content[-2000:])
        finally:
            if job.pids():
                job.stop()


def show_delta(folder, revision, step, allow=()):
    baseline=json.loads((folder/"manifest.json").read_text(encoding="utf8"))["files"]
    current=d.manifest_for(folder,revision)["files"]
    added=set(current)-set(baseline)
    removed=set(baseline)-set(current)
    changed={name for name in (set(current)&set(baseline)) if current[name]!=baseline[name]}
    excepted=set(allow)
    print("MAPID_SETUP_INSTALLED_DELTA",step,json.dumps({
        "added":sorted(added-excepted)[:45],
        "removed":sorted(removed)[:45],
        "changed":sorted(changed-excepted)[:45],
        "counts":[len(added-excepted),len(removed),len(changed-excepted)]
    }),flush=True)
    return not (added-excepted or removed or changed)


def run(exe,tmp,root,mesa,revision):
    d.need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
           os.getenv("GITHUB_REF") in ("refs/heads/feature/mapid-windows-integrado", "refs/heads/qa/mapid-win183-native") and
           revision==os.getenv("GITHUB_SHA") and tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
           and exe==tmp/"Blue-MapID-Lab.exe" and mesa==tmp/"blue-mapid-play-mesa",
           "installed-game witness is hosted only")
    root=d.own(root)
    state=d.read_state(root)
    d.need(state and state["current"]["revision"]==revision,"unexpected activated revision")
    folder=root/"versions"/revision
    dig=state["current"]["manifest_sha256"]
    d.verify(folder,revision,dig)
    game=d.plain(folder/"runtime")
    scripts=d.plain(game/"Data/Scripts.rxdata")
    base=scripts.read_bytes()
    diner=d.plain(game/"Data/Map598.rxdata")
    original_diner=diner.read_bytes()
    scratch=[]
    hook=game/"Data/kanto_reindexed_continue.rb"
    d.need(not hook.exists(),"unexpected test hook in clean runtime")
    try:
        for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            src=mesa/"x64"/name
            dest=d.plain(game/name)
            d.need(not os.path.lexists(dest),"fixture would replace installed renderer")
            if src.is_file():
                shutil.copyfile(d.plain(src),dest)
                scratch.append(dest)
        d.need(any(x.name=="opengl32.dll" for x in scratch),"no CI renderer")
        smoke(exe,game,tmp,revision)
        print("MAPID_SETUP_INSTALLED_CLEAN_GAME_WINDOW_OK",flush=True)
        d.need(show_delta(folder,revision,"after-clean-launch",[path.name for path in scratch]),
               "clean game launch wrote outside its profile")
        scripts.write_bytes(inject(base))
        prove_continue(game,tmp)
        d.need(diner.read_bytes()!=original_diner,"disk-only Continue witness was not written")
        print("MAPID_SETUP_INSTALLED_DISPOSABLE_CONTINUE_OK map=598 slot_unchanged=1",flush=True)
    finally:
        scripts.write_bytes(base)
        # Continue intentionally adds event 912 only to the disposable Diner
        # map on disk. Restore the exact installed bytes alongside the hook.
        diner.write_bytes(original_diner)
        hook.unlink(missing_ok=True)
        for path in scratch:
            path.unlink()
    show_delta(folder,revision,"after-temporary-witness-restored")
    d.verify(folder,revision,dig)
    print("MAPID_SETUP_INSTALL_OPEN_AND_CONTINUE_VERIFIED runtime_restored=1 personal_saves=0",flush=True)


if __name__=="__main__":
    run(*(Path(a).resolve(strict=True) for a in sys.argv[1:5]),sys.argv[5])
