"""Bound the native W06b save rehearsal to disposable hosted Windows only."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

from migration import VERSION, NATIVE_SLOT, digest, install, rollback
from windows_boot import DONOR, need, patch


def run(stock, authored, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    stock,authored = stock.resolve(strict=True),authored.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         stock.parent==authored.parent==runner and stock.name=="blue-mapid-donor","isolated hosted Windows only")
    need(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==DONOR,"donor mismatch")
    destination=stock/"BlueMapIDFixture"
    destination.mkdir()
    for name in ("MapInfos.rxdata","Map999.rxdata","Map1000.rxdata"):
        src=authored/name
        need(src.is_file() and not src.is_symlink() and src.stat().st_size<100_000,"invalid authored fixture")
        shutil.copyfile(src,destination/name)
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        source=mesa/"x64"/name
        if source.is_file():
            shutil.copy2(source,stock/name)
    need((stock/"opengl32.dll").is_file(),"verified renderer missing")
    profile=runner/"blue-mapid-w06-profile"
    profile.mkdir()
    saves=profile/"mapid-w06-model-native-saves"
    for p in (profile/"appdata",profile/"localappdata",profile/"candidate",saves):
        p.mkdir()
    (saves/".mapid-lab-synthetic").write_text(VERSION)
    scripts=stock/"Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(),Path(__file__).with_name("native_migration.rb").read_bytes()))
    slot=saves/NATIVE_SLOT
    nonce=secrets.token_hex(12)
    env = {k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,APPDATA=str(profile/"appdata"),
               LOCALAPPDATA=str(profile/"localappdata"),USERPROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",
               ALSOFT_DRIVERS="null")
    pids=[]
    def boot(mode,id_):
        with (profile/(mode+".log")).open("xb") as log:
            proc=subprocess.Popen([str(stock/"Game.exe")],cwd=stock,stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_MAPID_MODE":mode})
            try:
                status=proc.wait(timeout=100)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait()
                status="timeout"
        pids.append(proc.pid)
        if status!=0:
            stage=profile/"stage.txt"
            raise RuntimeError(f"native phase {mode} failed: {status}; " +
                               (stage.read_text(errors="replace") if stage.is_file() else "unknown stage"))
        witness=profile/(mode+".txt")
        need(witness.is_file() and witness.read_text()==f"{nonce},{mode},{id_},5,6,{id_},5,6",
             f"bad provenance or native position for {mode}")
    boot("old",999)
    original=slot.read_bytes()
    need(len(original)>100,"native original slot empty")
    original_digest=digest(original)
    boot("translate",1000)
    need(digest(slot.read_bytes())==original_digest,"staging rewrote the active save")
    candidate=(profile/"candidate"/NATIVE_SLOT).read_bytes()
    need(len(candidate)>100 and candidate!=original,"migration staged no native change")
    need(install(saves,original_digest,candidate,name=NATIVE_SLOT)=="installed","native bytes not published")
    migrated_digest=digest(slot.read_bytes())
    boot("reload",1000)
    need(digest(slot.read_bytes())==migrated_digest,"cold load changed active bytes")
    need(rollback(saves,name=NATIVE_SLOT)=="restored" and slot.read_bytes()==original,"exact native rollback failed")
    boot("restored",999)
    need(len(set(pids))==4 and slot.read_bytes()==original,"rollback reopen was not genuine")
    result={"marker":"MAPID_W06_WINDOWS_ONE_SLOT_ROLLBACK_OK","maps":[999,1000,1000,999],
            "pids":pids,"original_sha256":original_digest,"migrated_sha256":migrated_digest,
            "restored_sha256":digest(slot.read_bytes()),"destination_disk_only_event":44,
            "scope":"native one-slot fixture only, no arbitrary user save"}
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(result["marker"])


if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
