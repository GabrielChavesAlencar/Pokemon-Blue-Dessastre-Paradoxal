"""Mount exact staged terrain only in a stock Windows playground."""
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
from windows_boot import DONOR, need, patch

MAPS = {276, 277, 278, 1000, 1001, 2000, 2001, 3000, 3001}
DATA = {"Data/MapInfos.rxdata", "Data/Tilesets.rxdata"}
SEAMS = "276,East,0,277,West,0\n1001,North,0,1000,South,0\n2000,North,0,2001,South,0\n3000,North,2,3001,South,0\n"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(stock, staged, w05b, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    stock = stock.resolve(strict=True)
    staged = staged.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         stock.parent == staged.parent == runner and stock.name == "blue-mapid-donor",
         "not isolated Windows QA")
    need(subprocess.check_output(["git", "-C", str(stock), "rev-parse", "HEAD"], text=True).strip() == DONOR,
         "unexpected donor revision")
    proof = json.loads(w05b.read_text(encoding="utf-8"))
    need(proof["marker"] == "MAPID_W05_FOUR_REGION_STAGE_OK", "unverified source geometry")
    hashes = proof["staged"]["sha256"]
    original = {p: sha(p) for p in (stock / "Data").glob("Map*.rxdata") if re.fullmatch(r"Map[0-9]+\.rxdata", p.name)}
    need(len(original) == 207, "donor map inventory drift")
    old_index = loads((stock / "Data/MapInfos.rxdata").read_bytes())
    new_index = loads((staged / "Data/MapInfos.rxdata").read_bytes())
    old_palette = loads((stock / "Data/Tilesets.rxdata").read_bytes())
    new_palette = loads((staged / "Data/Tilesets.rxdata").read_bytes())
    need(set(new_index) - set(old_index) == MAPS and all(new_index[i] == r for i,r in old_index.items())
         and new_palette[:len(old_palette)] == old_palette, "legacy content rewritten")
    for rel, digest in hashes.items():
        need(rel in DATA or re.fullmatch(r"Data/Map(?:276|277|278|1000|1001|2000|2001|3000|3001)\.rxdata", rel) or
             re.fullmatch(r"Graphics/(?:Autotiles|Tilesets)/BlueLab_(?:kanto|johto|hoenn|sinnoh)_[A-Za-z0-9 .()_-]+\.png", rel),
             "wrong mount artifact")
        src, dst = staged / rel, stock / rel
        need(src.is_file() and not src.is_symlink() and sha(src) == digest, "mount digest mismatch")
        need(rel in DATA or not dst.exists(), f"mount would overwrite {rel}")
    for rel in hashes:
        dst = stock / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(staged / rel, dst)
    need(all(sha(p) == value for p,value in original.items()), "legacy map bytes changed")
    (stock / "Data/blue-lab-w05-connections.txt").write_text(SEAMS, encoding="ascii")
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        path = mesa / "x64" / name
        if path.is_file():
            shutil.copy2(path, stock / name)
    need((stock / "opengl32.dll").is_file(), "verified renderer missing")
    profile = runner / "blue-mapid-w05-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(), Path(__file__).with_name("composed_native.rb").read_bytes()))
    nonce = secrets.token_hex(12)
    env = {k: v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=nonce,
               APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"localappdata"),
               USERPROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    with (profile/"run.log").open("xb") as log:
        try:
            rc = subprocess.run([str(stock/"Game.exe")], cwd=stock, env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, timeout=110, check=False).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    witness = profile / "terrain.txt"
    if rc != 0 or not witness.is_file():
        stage = profile / "stage.txt"
        raise RuntimeError(f"composed native test failed ({rc}): " +
                           (stage.read_text(errors="replace") if stage.is_file() else "no stage"))
    need(witness.read_text() == nonce + ",276,277,276,1001,1000,1001,2000,2001,2000,3000,3001,3000,8", "wrong native terrain receipt")
    need(all(sha(p) == value for p,value in original.items()), "native run rewrote legacy map bytes")
    result = {"marker":"MAPID_W05_NATIVE_FOUR_REGION_TERRAIN_OK", "scenarios":[[276,277,276],[1001,1000,1001],[2000,2001,2000],[3000,3001,3000]],
              "original_maps_unchanged":len(original), "scope":"same disposable campaign, territory/seams only",
              "commit":os.environ["GITHUB_SHA"]}
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(result["marker"])


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
