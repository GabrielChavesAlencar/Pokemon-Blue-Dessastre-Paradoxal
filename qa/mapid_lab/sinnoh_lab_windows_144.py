"""Mount the validated Sinnoh Lab package in disposable Windows Actions only."""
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
CONTROL = {"Data/MapInfos.rxdata", "Data/Tilesets.rxdata"}
ART = re.compile(r"Graphics/(?:Autotiles|Tilesets)/BlueLab_sinnoh_[A-Za-z0-9_]+\.png\Z")
from projection import map_file
from windows_boot import DONOR, need, patch

IDS = set(range(3000,3144))
MARKER = "MAPID_SINNOH_SR05_NATIVE_144_TERRAIN_LOADS_OK"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(stock, staged, report, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    stock = stock.resolve(strict=True)
    staged = staged.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         stock.parent == staged.parent.parent == runner and staged.name == "terrain" and staged.parent.name == "mapid-sinnoh-sr02" and stock.name == "blue-mapid-donor",
         "not isolated Windows QA")
    need(subprocess.check_output(["git", "-C", str(stock), "rev-parse", "HEAD"], text=True).strip() == DONOR,
         "unexpected donor revision")
    proof = json.loads(report.read_text(encoding="utf-8"))
    need(proof["marker"] == "MAPID_SINNOH_SR04_144_TERRAINS_WITH_16_AUTHORED_STAGED_OK" and
         proof["original_staged"] == 128 and len(proof["authored_staged"]) == 16 and
         proof["stock_preserved"] == 207 and not proof["campaign_events_imported"],"unexpected staged data proof")
    hashes = proof["file_sha256"]
    needed=CONTROL|{"Data/"+map_file(i) for i in IDS}
    files={p.relative_to(staged).as_posix() for p in staged.rglob("*") if p.is_file() or p.is_symlink()}
    need(files==set(hashes) and needed<=files and
         len({n.casefold() for n in files})==len(files) and all(ART.fullmatch(n) for n in files-needed),
         "unexpected mount contents")
    for rel,digest in hashes.items():
        p=staged/rel
        need(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(staged) and sha(p)==digest,
             "mount file hash mismatch: "+rel)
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
    need(not receipt.exists(),"not a fresh Sinnoh Lab destination")
    for rel in hashes:
        dst = stock / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(staged / rel, dst)
    need(all(sha(p) == value for p,value in original.items()), "legacy map bytes changed")
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        path = mesa / "x64" / name
        if path.is_file():
            shutil.copy2(path, stock / name)
    need((stock / "opengl32.dll").is_file(), "verified renderer missing")
    profile = runner / "blue-mapid-sr05-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(), Path(__file__).with_name("sinnoh_lab_native_144.rb").read_bytes()))
    nonce = secrets.token_hex(12)
    env = {k: v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=nonce,
               APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"localappdata"),
               USERPROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    with (profile/"native.log").open("xb") as log:
        try:
            rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,env=env,stdin=subprocess.DEVNULL,
                              stdout=log,stderr=subprocess.STDOUT,timeout=240,check=False).returncode
        except subprocess.TimeoutExpired:
            rc="timeout"
    witness = profile/"terrain.txt"
    state = profile/"stage.txt"
    if rc != 0 or not witness.is_file():
        raise RuntimeError(f"Sinnoh full native setup failed ({rc}): " +
                           (state.read_text(encoding="utf-8",errors="replace") if state.is_file() else "no stage"))
    need(witness.read_text() == ",".join([nonce, *map(str,sorted(IDS))]),"native witness mismatch")
    need(not list((profile/"saves").iterdir()) and all(sha(p)==v for p,v in original.items()) and
         all(sha(stock/rel)==digest for rel,digest in hashes.items()),
         "native stage changed a map/file or created a save")
    result={"marker":MARKER, "loaded_ids":sorted(IDS),"author_terrains_loaded":128,
            "authored_terrains_loaded":16,"stock_maps_unchanged":len(original),
            "campaign_events_tested":False,"save_created":False,"commit":os.environ["GITHUB_SHA"]}
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(MARKER,"terrain_loads=144 original=128 authored=16 stock_unchanged=207")


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
