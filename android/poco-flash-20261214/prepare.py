"""Create an incremental Android Flash overlay. Never write to the input install."""
import argparse
import hashlib
import json
from pathlib import Path

BOOT="Data/kalos-android-boot.rb"
RUBY="Data/blue-mapid-kanto-flash/BlueAndroidKantoFlash.rb"
MARK=b'    load "Data/kalos-android-title.rb"'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def need(ok, why):
    if not ok:
        raise ValueError(why)

def stage(boot_path, expected, out, overlay):
    original=boot_path.read_bytes()
    need(boot_path.is_file() and not boot_path.is_symlink() and 0<len(original)<1_000_000 and
         sha(original)==expected and not out.exists() and out.parent.is_dir(),"a verified boot and fresh output are required")
    need(original.count(MARK)==1 and b"BlueKalosAndroidBoot.run" in original and b"BlueMapIDKalosStartSeal.crypto" in original
         and b"BlueAndroidKantoFlash" not in original,"not the expected single active Android boot")
    raw=overlay.read_bytes()
    need(raw.count(b"module BlueAndroidKantoFlash")==1,"unrecognized local overlay module")
    code=(f'    flash_loader = "{RUBY}"\n'
          f'    if File.file?(flash_loader) && !File.symlink?(flash_loader) && File.size(flash_loader) <= 64_000 && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(flash_loader)) == "{sha(raw)}"\n'
          '      load flash_loader\n'
          '      BlueAndroidKantoFlash.install!\n'
          '    end\n').encode()
    if b"\r\n" in original:
        code=code.replace(b"\n",b"\r\n")
    after=original.replace(MARK,code+MARK,1)
    need(after.replace(code,b"",1)==original,"unrelated boot changes")
    out.mkdir()
    for label,b in ((BOOT,after),(RUBY,raw)):
        dst=out/label
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(b)
    (out/"receipt.json").write_text(json.dumps({"schema":"mapid-android-kanto-flash-incremental-v1",
         "required_boot_sha256":expected,"files":{BOOT:sha(after),RUBY:sha(raw)},
         "phone_install":False,"saves_read_or_written":0,"original_boot_required_for_rollback":True},
         sort_keys=True)+"\n",encoding="utf8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("boot",type=Path)
    p.add_argument("reviewed_boot_sha256")
    p.add_argument("output",type=Path)
    a=p.parse_args()
    stage(a.boot,a.reviewed_boot_sha256,a.output,Path(__file__).with_name("BlueAndroidKantoFlash.rb"))
