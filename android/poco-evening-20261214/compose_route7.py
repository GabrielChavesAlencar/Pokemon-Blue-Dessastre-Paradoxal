"""Compose the exact two independently staged overlays; never install to an existing game."""
from argparse import ArgumentParser
from hashlib import sha256
import json,re,tarfile
from pathlib import Path
BOOT="Data/kalos-android-boot.rb"
FLASH="Data/blue-mapid-kanto-flash/BlueAndroidKantoFlash.rb"
AUDIO="Data/blue-kanto-music.txt"
PORT="Data/blue-kalos-android-port/verified-inputs.txt"
R7={BOOT,PORT,"Data/kalos-local-seal.rb","Data/kalos-local-seal-sha256.txt",
    "Data/blue-kalos-win-r04-native-boot.txt","Data/blue-mapid-kalos-xy-stage/encounters_x.txt",
    "Data/blue-mapid-kalos-xy-stage/encounters_y.txt"}
ALL=R7|{FLASH,AUDIO}
PIN="ac9252d9b986ececdd53ff2e9ee26f7bd0000e71b532af35a8b8631c0bcfbd72"
def hexdigest(b):return sha256(b).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def read(root,path):
    f=root/path
    ck(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root.resolve()) and 0<f.stat().st_size<600000,
       "expected canonical staged file: "+path)
    return f.read_bytes()
def stage(archive,base,route,out):
    ck(not out.exists() and out.parent.is_dir() and hexdigest(archive.read_bytes())==PIN,"new output and exact baseline required")
    with tarfile.open(archive,"r:gz") as t:
        files={}
        for row in t:
            p=row.name
            if p not in ALL:continue
            ck(p not in files and row.isfile() and 0<row.size<600000,"bad original scope")
            files[p]=t.extractfile(row).read()
    ck(set(files)==ALL-{FLASH},"missing expected baseline")
    dry=json.loads(read(base,"receipt.json"))
    ck(dry["protected_save_paths_read_or_written"]==0 and dry["no_on_device_mutation"] and
       set(dry["files"])=={BOOT,FLASH,AUDIO},"bad previous staging proof")
    foundation={p:read(base,p) for p in dry["files"]}
    ck(all(dry["files"][p]["after"]==hexdigest(b) and dry["files"][p]["before"]==
        (hexdigest(files[p]) if p in files else None) for p,b in foundation.items()),"foundation preimage mismatch")
    rows={p:read(route,p) for p in R7}
    key=rb'    BlueKalosAndroidPort.install!\("[0-9a-f]{64}"\)'
    orig=re.findall(key,foundation[BOOT]);new=re.findall(key,rows[BOOT])
    ck(len(orig)==len(new)==1 and rows[BOOT].replace(new[0],orig[0],1)==foundation[BOOT] and
       hexdigest(rows[PORT]).encode() in new[0] and
       hexdigest(foundation[FLASH]).encode() in rows[BOOT],"overlapping or missing boot edits")
    content={**foundation,**rows}
    ck(set(content)==ALL and len(content)==9,"unexpected content in patch")
    out.mkdir()
    for name,raw in sorted(content.items()):
        d=out/name;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(raw)
    receipt={"schema":"mapid-poco-kalos-evening-stage-v1","source_archive_sha256":PIN,
      "phone_install":False,"phone_tested":False,"save_files_read_or_written":0,
      "scope":["flash","rock-tunnel-bgm","route-7-normal-encounters"],
      "runtime_preflight":["verify live hashes, including both signer chains",
        "inspect real route 7 land/flower terrain and loaded X/Y module",
        "rebase on any installed AV difference; never replace full boot by historical copy"],
      "files":{p:{"before":hexdigest(files[p]) if p in files else None,"after":hexdigest(raw),"bytes":len(raw)}
         for p,raw in sorted(content.items())}}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_POCO_FLASH_BGM_R07_COMPOSED_OK files=9 boot_both=true phone=false saves=0")
if __name__=="__main__":
    p=ArgumentParser()
    for s in ("archive","base","route","out"):p.add_argument(s,type=Path)
    a=p.parse_args();stage(a.archive,a.base,a.route,a.out)
