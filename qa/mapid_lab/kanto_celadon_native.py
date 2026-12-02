"""Build anonymous Diner/Pallet competing-ID fixture; exercise native stock save/reload."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

from kanto_remap_audit import ARCHIVE_SHA, digest as file_digest
from geometry_compose import compose
from migration import VERSION, NATIVE_SLOT, digest, install, rollback
from server.ruby_marshal import loads
from stage import serialize
from windows_boot import DONOR, need, patch

MARKER="MAPID_KANTO_KR03B_NATIVE_CELADON_DISK_RELOAD_AND_ROLLBACK_OK"
OLD_ID=276
NEW_ID=598
HASHES={5:"66f03a32f49bab65fc2d753e2b039c271d9cc3a5d02b4a7a1a790217ff804e0b",
        125:"ab72d344ccc2f3928b377770d8b0e3b647321035861af1746e36d40ab28bbb36"}

def fixture(stock,source,archive,root):
    need(file_digest(archive)==ARCHIVE_SHA,"archive mismatch")
    for sid,sha in HASHES.items():
        need(file_digest(source/"Data"/f"Map{sid:03d}.rxdata")==sha,"source map drift")
    di=stock/"Data"
    base=(di/"MapInfos.rxdata").read_bytes()
    palette=(di/"Tilesets.rxdata").read_bytes()
    before=loads(base)
    need(len(before)==207 and not {OLD_ID,NEW_ID}&before.keys(),"original base maps changed")
    def row(s,d):
        return {"region":"kanto","source_id":s,"lab_id":d}
    old=compose({"kanto":source},{"samples":[row(125,OLD_ID)]},base,palette,root/"old")
    new=compose({"kanto":source},{"samples":[row(125,NEW_ID),row(5,OLD_ID)]},base,palette,root/"new")
    names={i:f"Data/Map{i:03d}.rxdata" for i in (OLD_ID,NEW_ID)}
    a,b=old["contents"],new["contents"]
    need(a[names[OLD_ID]]==b[names[NEW_ID]],"Diner bytes differ across profile fixtures")
    for filepath in b:
        if filepath not in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata"):
            dst=stock/filepath
            need(not os.path.lexists(dst),"scratch asset would overwrite original")
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(a.get(filepath,b[filepath]))
    i_old=loads(a["Data/MapInfos.rxdata"]); i_new=loads(b["Data/MapInfos.rxdata"])
    hybrid=dict(i_new);hybrid[OLD_ID]=i_old[OLD_ID]
    need({i:hybrid[i] for i in before}==before and i_new[OLD_ID]!=i_old[OLD_ID],"index identity mismatch")
    (di/"MapInfos.rxdata").write_bytes(serialize(hybrid))
    (di/"Tilesets.rxdata").write_bytes(b["Data/Tilesets.rxdata"])
    return names[OLD_ID],b[names[OLD_ID]],b["Data/MapInfos.rxdata"],serialize(hybrid)

def run(stock,source,archive,mesa,receipt):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    stock=stock.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and stock.parent==runner and
         stock.name=="blue-mapid-donor" and source.resolve().is_relative_to(runner) and
         receipt.resolve().parent==runner and not receipt.exists(),"disposable hosted Windows only")
    need(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==DONOR,"base revision mismatch")
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        a=mesa/"x64"/f
        if a.is_file():
            shutil.copy2(a,stock/f)
    need((stock/"opengl32.dll").is_file(),"verified renderer missing")
    profile=runner/"blue-mapid-kr03b-profile"; profile.mkdir()
    saves=profile/"mapid-w06-model-native-saves"
    for p in (profile/"appdata",profile/"localappdata",profile/"candidate",saves):
        p.mkdir()
    (saves/".mapid-lab-synthetic").write_text(VERSION)
    old_file,new_pallet,new_index,old_index=fixture(stock,source,archive,profile)
    scripts=stock/"Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(),Path(__file__).with_name("kanto_celadon_native.rb").read_bytes()))
    slot=saves/NATIVE_SLOT
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,APPDATA=str(profile/"appdata"),
       LOCALAPPDATA=str(profile/"localappdata"),USERPROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    pids=[]
    def boot(mode,id_):
        with (profile/(mode+".log")).open("xb") as log:
            proc=subprocess.Popen([str(stock/"Game.exe")],cwd=stock,stdin=subprocess.DEVNULL,stdout=log,
                 stderr=subprocess.STDOUT,env={**env,"BLUE_MAPID_MODE":mode})
            try:
                status=proc.wait(timeout=110)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait();status="timeout"
        pids.append(proc.pid)
        if status!=0:
            stage=profile/"stage.txt"
            raise RuntimeError(f"native {mode}: {status}; "+(stage.read_text(errors="replace") if stage.is_file() else "unknown stage"))
        witness=profile/(mode+".txt")
        need(witness.is_file() and witness.read_text()==f"{nonce},{mode},{id_},6,9,{id_},6,9",
             f"wrong native position/checkpoint in {mode}")
    boot("old",OLD_ID)
    original=slot.read_bytes(); old_diner=(stock/old_file).read_bytes()
    need(len(original)>100,"empty original slot")
    boot("translate",NEW_ID)
    candidate=(profile/"candidate"/NATIVE_SLOT).read_bytes()
    need(slot.read_bytes()==original and len(candidate)>100 and candidate!=original,"unreviewed candidate bytes")
    need(install(saves,digest(original),candidate,name=NATIVE_SLOT)=="installed","native slot transaction failed")
    (stock/old_file).write_bytes(new_pallet)
    (stock/"Data/MapInfos.rxdata").write_bytes(new_index)
    boot("reload",NEW_ID)
    need(slot.read_bytes()==candidate,"cold reload modified migrated slot")
    need(rollback(saves,name=NATIVE_SLOT)=="restored","slot rollback failed")
    (stock/old_file).write_bytes(old_diner)
    (stock/"Data/MapInfos.rxdata").write_bytes(old_index)
    boot("restored",OLD_ID)
    need(len(set(pids))==4 and slot.read_bytes()==original,"rollback did not reopen legacy bytes in separate process")
    result={"marker":MARKER,"maps":[OLD_ID,NEW_ID,NEW_ID,OLD_ID],"original_sha256":digest(original),
            "migrated_sha256":digest(candidate),"restored_sha256":digest(slot.read_bytes()),
            "legacy_276_diner_replaced_on_disk_with_pallet_during_reload":True,"destination_disk_only_event":44,
            "scope":"anonymous stock Game.load, original Diner geometry only; no title Continue, production or personal save"}
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(MARKER)
if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
