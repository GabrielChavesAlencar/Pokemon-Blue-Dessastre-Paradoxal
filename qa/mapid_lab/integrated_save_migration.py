"""Hosted proof of fixed anonymous Celadon slot conversion and byte-exact rollback."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

from integrated_gate_a import read_map_data
from kanto_remap_audit import ROOT, need
from kanto_reindexed_continue import inject, physical_space
from windows_owned_job import OwnedWindowsJob
from kanto_synthetic_save import OLD_REV, PROFILE_K06, fixture_data
from migration import NATIVE_SLOT, VERSION, atomic, digest, install, rollback
from projection import Source
from registry import RegistryError

MARKER = "MAPID_INTEGRATED_IM03_NATIVE_CONTINUE_MIGRATED_AND_RESTORED_OK"


def provenance(claim, original, diner):
    if claim != {"profile":PROFILE_K06,"revision":OLD_REV,
                 "slot_sha256":digest(original),"synthetic_diner_sha256":digest(diner)}:
        raise RegistryError("missing or inconsistent synthetic save provenance")
    projection = fixture_data()
    need(projection.id_for(Source(PROFILE_K06,OLD_REV,276),"script-constant")==598,
         "approved owner no longer maps to Diner 598")


def run(game, previous, receipt):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    game=game.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/feature/mapid-windows-integrado" and
         game==(ROOT/".blue-work/kanto-mapid-reindexed-182").resolve() and
         previous.resolve(strict=True).parent==receipt.resolve().parent==tmp and not receipt.exists(),
         "not the disposable integrated build")
    report=json.loads(previous.read_text(encoding="utf8"))
    need(report["marker"]=="MAPID_INTEGRATED_CONTINUE_BASELINE_990_DINER_598_OK" and
         report["map"]==598 and report["synthetic_slot_unchanged"],"missing same-job Continue control")
    profile=tmp/"blue-mapid-im02-profile"
    profile.mkdir()
    saves=profile/"mapid-w06-model-integrated-saves"
    for folder in (saves,profile/"candidate",profile/"home",profile/"roaming",profile/"local"):
        folder.mkdir()
    (saves/".mapid-lab-synthetic").write_text(VERSION,encoding="ascii")
    data=game/"Data"
    slot=saves/NATIVE_SLOT
    map276=data/"Map276.rxdata"
    pallet=read_map_data(data,map276.name)
    diner=read_map_data(data,"Map598.rxdata")
    index=read_map_data(data,"MapInfos.rxdata")
    palettes=read_map_data(data,"Tilesets.rxdata")
    need(diner!=pallet,"integrated Pallet and Diner must differ")
    scripts=data/"Scripts.rxdata"
    former=scripts.read_bytes()
    hook=data/"integrated_save_migration.rb"
    with hook.open("xb") as f:
        f.write(Path(__file__).with_suffix(".rb").read_bytes())
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET","PASSWORD"))}
    env.update(BLUE_MAPID_KR05A_ROOT=str(profile),BLUE_MAPID_KR04D_NONCE=nonce,
               APPDATA=str(profile/"roaming"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    pids=[]
    def boot(phase, at, sha=""):
        if sha:
            need(digest(read_map_data(saves,NATIVE_SLOT))==sha,"slot changed before cold boot")
        error=profile/"error.txt"
        with (profile/(phase+".log")).open("xb") as log:
            proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_MAPID_KR05A_PHASE":phase})
            try:
                result=proc.wait(timeout=65)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                result="timeout"
        pids.append(proc.pid)
        if result!=0:
            detail=error.read_text(errors="replace") if error.is_file() else "no native error trace"
            raise RuntimeError(f"{phase}: {result}: {detail[-6500:]}")
        need((profile/(phase+".txt")).read_text(encoding="ascii")==f"{nonce},{phase},{at},6,9",
             "incorrect cold native position")
        if sha:
            need(digest(read_map_data(saves,NATIVE_SLOT))==sha,"slot changed during cold boot")
    def choose_continue(phase, at, expected):
        # Present the exact transaction bytes in the stock menu's File A slot,
        # isolated from the original, backup, and pending journal.
        menu=profile/phase
        menu.mkdir()
        visible=menu/"File A.rxdata"
        with visible.open("xb") as f:
            f.write(expected)
        ready=profile/(phase+"-ready.txt")
        choice=profile/(phase+"-choice.txt")
        witness=profile/(phase+".txt")
        error=profile/"error.txt"
        def fail(why):
            detail=error.read_text(errors="replace") if error.is_file() else "no native error trace"
            raise RuntimeError(f"{phase}: {why}: {detail[-6500:]}")
        with (profile/(phase+".log")).open("xb") as log,OwnedWindowsJob() as owned:
            pid=owned.start(game/"Game.exe",game,{**env,"BLUE_MAPID_KR05A_PHASE":phase},log,())
            pids.append(pid)
            deadline=time.monotonic()+60
            while not ready.exists() and owned.poll(125) is None and time.monotonic()<deadline:
                pass
            if not ready.is_file() or ready.read_bytes()!=f"{nonce},File A,0".encode():
                fail("actual game load menu was not observed")
            need(visible.read_bytes()==expected and slot.read_bytes()==expected,"slot changed before menu selection")
            physical_space(owned,pid,game,visible)
            deadline=time.monotonic()+60
            while owned.poll(125) is None and time.monotonic()<deadline:
                pass
            if owned.poll(0)!=0 or not choice.is_file() or not witness.is_file():
                fail("native Continue not proven")
        need(choice.read_bytes()==f"{nonce},File A,0".encode() and
             witness.read_bytes()==f"{nonce},{phase},{at},6,9".encode() and
             visible.read_bytes()==expected and slot.read_bytes()==expected,
             "Continue did not preserve exactly the tested save or destination")

    bootstrap=(ROOT/"game/Data/Scripts.rxdata").read_bytes()
    try:
        scripts.write_bytes(inject(bootstrap,migration=True))
        atomic(map276,diner)
        boot("seed",276)
        need(slot.is_file() and not slot.is_symlink(),"missing synthetic native seed")
        original=slot.read_bytes()
        claim={"profile":PROFILE_K06,"revision":OLD_REV,"slot_sha256":digest(original),
               "synthetic_diner_sha256":digest(diner)}
        refused=0
        for wrong in (None,{**claim,"profile":"johto_preview"},{**claim,"slot_sha256":"0"*64}):
            try:
                provenance(wrong,original,diner)
            except RegistryError:
                refused+=1
            else:
                raise RuntimeError("unverified save provenance accepted")
        need(refused==3 and slot.read_bytes()==original,"failed provenance mutated the slot")
        provenance(claim,original,diner)
        boot("translate",598,digest(original))
        candidate=read_map_data(profile/"candidate",NATIVE_SLOT)
        need(slot.read_bytes()==original and candidate!=original,"translation overwrote the original or made no change")
        need(install(saves,digest(original),candidate,name=NATIVE_SLOT)=="installed","native migration not written")
        try:
            install(saves,digest(original),candidate,name=NATIVE_SLOT)
        except RegistryError:
            pass
        else:
            raise RuntimeError("a repeated transaction overwrote the backup")
        need(slot.read_bytes()==candidate and (saves/"synthetic.backup").read_bytes()==original,
             "repeat changed the migrated slot or backup")
        atomic(map276,pallet)
        boot("reload",598,digest(candidate))
        need(slot.read_bytes()==candidate,"native reload changed installed bytes")
        choose_continue("continue-migrated",598,candidate)
        need(rollback(saves,name=NATIVE_SLOT)=="restored" and
             rollback(saves,name=NATIVE_SLOT)=="already_original" and slot.read_bytes()==original,
             "byte-for-byte or repeated rollback failed")
        atomic(map276,diner)
        boot("restored",276,digest(original))
        choose_continue("continue-restored",276,original)
        need(len(set(pids))==6 and slot.read_bytes()==original,"original did not load in cold process unchanged")
    finally:
        atomic(map276,pallet)
        scripts.write_bytes(former)
    need(map276.read_bytes()==pallet and (data/"Map598.rxdata").read_bytes()==diner and
         (data/"Tilesets.rxdata").read_bytes()==palettes and (data/"MapInfos.rxdata").read_bytes()==index,
         "integrated map data changed")
    proof={"marker":MARKER,"positions":[276,598,598,276],"origin":"disposable synthetic K06 fixture",
           "source_revision":OLD_REV,"refused_provenance_cases":refused,"same_original_bytes":True,
           "repeat_did_not_overwrite":True,"cold_processes":len(pids),"personal_saves":False,
           "interactive_migrated_continue":True,"interactive_restored_continue":True,"original_sha256":digest(original),
           "migrated_sha256":digest(candidate)}
    with receipt.open("x",encoding="utf8") as out:
        json.dump(proof,out,indent=2)
    print(MARKER,"maps=276/598/598/276 rejected=3 rollback=exact native_continue=2",flush=True)


if __name__=="__main__":
    run(*(Path(p) for p in sys.argv[1:]))
