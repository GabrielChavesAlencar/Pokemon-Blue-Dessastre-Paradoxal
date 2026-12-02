"""Run only the scratch Windows donor and require a genuine receipt."""
import os
from pathlib import Path
import subprocess
import sys
import time

from standalone import GIT_BLOBS,PE,git_blob,need,read
from laverre_dazzling_case import PROOF


def run(game,driver,result):
    need(os.name=="nt" and os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted","Hosted Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game,result,driver=(p.resolve(strict=True) for p in (game,result,driver))
    need(game==work/"Kalos-Windows-Stock" and result==work/"Kalos-Windows-QA-result" and
         driver==work/"Kalos-Windows-Mesa","Unexpected runner roots")
    item_blob="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"
    need(git_blob(read(game,"Data/items.dat"))==item_blob,"Wrong original stock items.dat before isolated QA")
    exe=read(game,"Game.exe")
    need(exe.startswith(PE) and git_blob(exe)==GIT_BLOBS["Game.exe"],"Wrong native Windows executable")
    for dll in driver.rglob("*.dll"):
        if dll.parent.name.lower()!="x64":
            continue
        need(not dll.is_symlink(),"Driver contains unexpected link")
        target=game/dll.name
        if target.exists():
            continue
        with target.open("xb") as f:
            f.write(dll.read_bytes())
    need((game/"opengl32.dll").is_file(),"Missing native Windows graphics driver")
    for n in ("blue-kalos-laverre-gym-ready.txt","blue-kalos-laverre-services-ready.txt","blue-kalos-laverre-trail-ready.txt","blue-kalos-prism-tower-ready.txt","blue-kalos-lumiose-north-ready.txt","blue-kalos-power-generator-ready.txt","blue-kalos-power-plant-ready.txt","blue-kalos-r13-fly-ready.txt","blue-kalos-fly-policy-ready.txt","blue-kalos-coumarine-rail-ready.txt","blue-kalos-r12-surf-ready.txt","blue-kanto-install.json"):
        need(not (game/"Data"/n).exists(),"Readiness unexpectedly active")
    logpath=result/"native-engine.txt"
    trace=result/"stages.txt"
    proof=result/"native-proof.txt"
    error=game/"Data/laverre-dazzling-windows-error.txt"
    for attempt in (1,2):
        need(not proof.exists() and not error.exists() and not trace.exists(),"Stale or partial native QA")
        profile=work/f"Kalos-Windows-QA-profile-{attempt}"
        profile.mkdir()
        for child in ("Roaming","Local"):
            (profile/child).mkdir()
        env={**os.environ,"APPDATA":str(profile/"Roaming"),"LOCALAPPDATA":str(profile/"Local"),
             "USERPROFILE":str(profile),"HOME":str(profile),"KALOS_WINDOWS_LAVERRE_DAZZLING_RESULT":str(result),
             "GALLIUM_DRIVER":"llvmpipe","ALSOFT_DRIVERS":"null"}
        with logpath.open("ab") as log, subprocess.Popen([str(game/"Game.exe")],cwd=game,env=env,
            stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT) as proc:
            start=time.monotonic()
            while proc.poll() is None:
                elapsed=time.monotonic()-start
                if elapsed>260 or (elapsed>80 and not trace.is_file()):
                    proc.kill()
                    break
                time.sleep(0.5)
        body=trace.read_text(encoding="ascii") if trace.is_file() else "(stock Game.exe trace not reached)"
        print(f"Stock Windows donor attempt {attempt}, exit {proc.returncode}\n{body[-8000:]}",flush=True)
        if error.is_file():
            raise RuntimeError(error.read_text(encoding="utf-8",errors="replace")[:12000])
        need(git_blob(read(game,"Data/items.dat"))==item_blob,"Stock items.dat changed during isolated QA")
        if proc.returncode==0 and proof.is_file() and proof.read_text("ascii")==PROOF:
            print(PROOF,flush=True)
            return
        if trace.exists():
            raise RuntimeError("Native Windows proof started but did not complete")
    raise RuntimeError("Windows stock Game.exe did not reach trace; engine tail: "+
                       logpath.read_bytes()[-4000:].decode("utf-8",errors="replace"))


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
