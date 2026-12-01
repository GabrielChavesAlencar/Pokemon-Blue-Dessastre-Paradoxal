"""Run only the scratch Windows donor and require a genuine receipt."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from standalone import GIT_BLOBS,PE,git_blob,need,read
from shalour_powerup_case import PROOF,verify_protected,stock_tm98_digest


def run(game,driver,result):
    need(os.name=="nt" and os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted","Hosted Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game,result,driver=(p.resolve(strict=True) for p in (game,result,driver))
    need(game==work/"Kalos-Windows-Stock" and result==work/"Kalos-Windows-QA-result" and
         driver==work/"Kalos-Windows-Mesa","Unexpected runner roots")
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
    for n in ("blue-kalos-glittering-ready.txt","blue-kalos-connecting-ready.txt","blue-kalos-cyllage-ready.txt","blue-kalos-geosenge-ready.txt","blue-kalos-reflection-ready.txt","blue-kalos-shalour-tower-ready.txt"):
        need(not (game/"Data"/n).exists(),"Readiness unexpectedly active")
    protected=json.loads((result/"protected.json").read_text(encoding="ascii"))
    verify_protected(game,protected)
    tm98=(result/"stock-tm98.sha256").read_text(encoding="ascii")
    need(stock_tm98_digest(game)==tm98,"Stock TM98 failed pre-run hash")
    logpath=result/"native-engine.txt"
    trace=result/"stages.txt"
    proof=result/"native-proof.txt"
    error=game/"Data/shalour-powerup-windows-error.txt"
    for attempt in (1,2):
        need(not proof.exists() and not error.exists() and not trace.exists(),"Stale or partial native QA")
        profile=work/f"Kalos-Windows-QA-profile-{attempt}"
        profile.mkdir()
        for child in ("Roaming","Local"):
            (profile/child).mkdir()
        env={**os.environ,"APPDATA":str(profile/"Roaming"),"LOCALAPPDATA":str(profile/"Local"),
             "USERPROFILE":str(profile),"HOME":str(profile),"KALOS_WINDOWS_SHALOUR_POWERUP_RESULT":str(result),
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
        for line in body.splitlines():
            if line.startswith(("POWERUP_",)):
                print(line,flush=True)
        verify_protected(game,protected)
        need(stock_tm98_digest(game)==tm98,"Stock TM98 changed during candidate run")
        print("POWERUP_STOCK_TM98_RECORD_SHA256 "+tm98,flush=True)
        print("POWERUP_PROTECTED_SHA256_207_STOCK_MAPS_AND_ITEMS_DAT",flush=True)
        if error.is_file():
            raise RuntimeError(error.read_text(encoding="utf-8",errors="replace")[:12000])
        if proc.returncode==0 and proof.is_file() and proof.read_text("ascii")==PROOF:
            need(not (game/"Data/blue-kalos-shalour-gym-ready.txt").exists(),
                 "Detached QA readiness marker left behind")
            print(PROOF,flush=True)
            return
        if trace.exists():
            raise RuntimeError("Native Windows proof started but did not complete")
    raise RuntimeError("Windows stock Game.exe did not reach trace; engine tail: "+
                       logpath.read_bytes()[-4000:].decode("utf-8",errors="replace"))


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
