"""Mount the validated Hoenn Lab package in disposable Windows Actions only."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

from verify_fixture import loads
from hoenn_lab_package import IDS, CONTROL, SEAM, verify
from windows_boot import DONOR, need, patch

SEAM_TEXT = SEAM


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(stock, staged, jr02, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    stock = stock.resolve(strict=True)
    staged = staged.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         stock.parent == staged.parent == runner and stock.name == "blue-mapid-donor",
         "not isolated Windows QA")
    need(subprocess.check_output(["git", "-C", str(stock), "rev-parse", "HEAD"], text=True).strip() == DONOR,
         "unexpected donor revision")
    proof = json.loads(jr02.read_text(encoding="utf-8"))
    hashes = verify(staged,proof)
    original = {p: sha(p) for p in (stock / "Data").glob("Map*.rxdata") if re.fullmatch(r"Map[0-9]+\.rxdata", p.name)}
    need(len(original) == 207, "donor map inventory drift")
    old_index = loads((stock / "Data/MapInfos.rxdata").read_bytes())
    new_index = loads((staged / "Data/MapInfos.rxdata").read_bytes())
    old_palette = loads((stock / "Data/Tilesets.rxdata").read_bytes())
    new_palette = loads((staged / "Data/Tilesets.rxdata").read_bytes())
    need(set(new_index) - set(old_index) == IDS and all(new_index[i] == r for i,r in old_index.items())
         and new_palette[:len(old_palette)] == old_palette, "legacy content rewritten")
    for rel in hashes:
        need(rel in CONTROL or not (stock/rel).exists(), f"mount would overwrite {rel}")
    conn = stock / "Data/blue-lab-hr02b-connections.txt"
    need(not conn.exists() and not receipt.exists(),"not a fresh Hoenn Lab destination")
    for rel in hashes:
        dst = stock / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(staged / rel, dst)
    need(all(sha(p) == value for p,value in original.items()), "legacy map bytes changed")
    conn.write_text(SEAM_TEXT, encoding="ascii")
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        path = mesa / "x64" / name
        if path.is_file():
            shutil.copy2(path, stock / name)
    need((stock / "opengl32.dll").is_file(), "verified renderer missing")
    profile = runner / "blue-mapid-hr02b-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(), Path(__file__).with_name("hoenn_lab_native_batch.rb").read_bytes()))
    nonce = secrets.token_hex(12)
    env = {k: v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=nonce,
               APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"localappdata"),
               USERPROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    xy=proof["dive_point"]
    need(proof["dive_cells"]==136 and len(xy)==2 and all(type(x) is int and x>=0 for x in xy),
         "not a certified Route124 point")
    metadata=stock/"Data/blue-lab-hr03-metadata.txt"
    with metadata.open("x",encoding="ascii") as fd:
        fd.write("[2002]\nName = Route 124 [QA]\nDiveMap = 2003\n[2003]\nName = Route 124 Underwater [QA]\n")
    xy_text=",".join(map(str,xy))
    env["BLUE_MAPID_HOENN_HR03_POINT"]=xy_text
    def launch(mode,filename,suffix):
        with (profile/(mode+".log")).open("xb") as log:
            try:
                rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,env=dict(env,BLUE_MAPID_HOENN_HR03_MODE=mode),
                                  stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                                  timeout=160,check=False).returncode
            except subprocess.TimeoutExpired:
                rc="timeout"
        proof_file=profile/filename
        failed=profile/"stage.txt"
        if rc!=0 or not proof_file.is_file():
            raise RuntimeError(f"Hoenn {mode} failed ({rc}): "+
                               (failed.read_text(errors="replace") if failed.is_file() else "no stage"))
        need(proof_file.read_text()==nonce+suffix,"wrong native Route124 witness")

    launch("seed","terrain.txt",",2000,2001,2000,2002,2003,"+xy_text+",1")
    slot=profile/"saves/File A.rxdata"
    need(slot.is_file() and not slot.is_symlink(),"missing anonymous save")
    before=sha(slot)
    launch("reload","surface.txt",",2002,"+xy_text+",1")
    need(sha(slot)==before and list(slot.parent.iterdir())==[slot],"cold reload changed synthetic save")
    need(all(sha(p) == value for p,value in original.items()), "native run rewrote legacy map bytes")
    result = {"marker":"MAPID_HOENN_HR02B_NATIVE_2000_2003_TERRAIN_OK", "scenarios":[[2000,2001,2000]],"dive_maps_loaded":[2002,2003],
              "original_maps_unchanged":len(original), "scope":"stock native terrain, Dive, cold reload and resurfacing; not Hoenn story gating or legacy migration",
              "dive":{"from":2002,"to":2003,"point":xy,"cold_save_unchanged":True},
              "commit":os.environ["GITHUB_SHA"]}
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(result["marker"])
    print("MAPID_HOENN_HR03_DIVE_124_COLD_RELOAD_SURFACE_OK")


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
