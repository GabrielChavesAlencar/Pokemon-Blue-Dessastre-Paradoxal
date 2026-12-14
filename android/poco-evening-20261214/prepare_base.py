"""Prepare the already reviewed Flash and Rock Tunnel fixes, not an installer."""
import argparse, hashlib, importlib.util, json, tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BOOT="Data/kalos-android-boot.rb"
MUSIC="Data/blue-kanto-music.txt"
FLASH="Data/blue-mapid-kanto-flash/BlueAndroidKantoFlash.rb"
ARCHIVE_PIN="ac9252d9b986ececdd53ff2e9ee26f7bd0000e71b532af35a8b8631c0bcfbd72"
BEFORE={BOOT:"db398a8ca7a42dde8dc17cac541653f0ced3366c9af8a7abe931888af3236cbd",
        MUSIC:"204a52d5975bd8890093d3dfe68377d04c667211f5969e16b31b72d846173e88",FLASH:None}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def import_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj);return obj
def prepare(bundle,out):
    need(not out.exists() and out.parent.is_dir(),"use a new staging directory")
    need(bundle.is_file() and not bundle.is_symlink() and bundle.stat().st_size==1858310 and
         sha(bundle.read_bytes())==ARCHIVE_PIN,"archive baseline mismatch")
    selected={}
    with tarfile.open(bundle,"r:gz") as f:
        for item in f:
            if item.name not in (BOOT,MUSIC):continue
            need(item.isfile() and 0<item.size<150000 and item.name not in selected,"input not canonical")
            value=f.extractfile(item).read()
            need(sha(value)==BEFORE[item.name],"input preimage changed")
            selected[item.name]=value
    need(set(selected)=={BOOT,MUSIC},"missing inputs")
    flash=import_module("flash_prepare",ROOT/"android/poco-flash-20261214/prepare.py")
    music=import_module("bgm_prepare",ROOT/"scripts/music/audit_poco_map_bgm.py")
    updated=music.stage(selected[MUSIC])
    import tempfile
    with tempfile.TemporaryDirectory(prefix="mapid-flash-") as tmp:
        p=Path(tmp)
        (p/"boot.rb").write_bytes(selected[BOOT])
        flash.stage(p/"boot.rb",BEFORE[BOOT],p/"flash",ROOT/"android/poco-flash-20261214/BlueAndroidKantoFlash.rb")
        files={BOOT:(p/"flash"/BOOT).read_bytes(),FLASH:(p/"flash"/FLASH).read_bytes(),MUSIC:updated}
    out.mkdir()
    for path,raw in files.items():
        f=out/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
    manifest={"scope":"poco-flash-kanto-bgm-base-only","phone_tested":False,"phone_install":False,
      "protected_save_paths_read_or_written":0,"no_on_device_mutation":True,
      "status_on_mismatched_preimage":"stop; rebuild against signed current Data files; never overwrite other overlays",
      "files":{path:{"before":BEFORE[path],"after":sha(raw),"bytes":len(raw)} for path,raw in sorted(files.items())}}
    (out/"receipt.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_POCO_KANTO_FLASH_BGM_STAGED_OK files=3 save_files=0 phone=false")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();prepare(a.archive,a.out)
