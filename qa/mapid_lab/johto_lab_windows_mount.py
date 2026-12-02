"""Mount the validated Johto Lab package in disposable Windows Actions only."""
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
from johto_lab_package import IDS, CONTROL, SEAM, verify
from windows_boot import DONOR, need, patch

SEAM_TEXT = ",".join(map(str,SEAM)) + "\n"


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
    conn = stock / "Data/blue-lab-jr02-connections.txt"
    need(not conn.exists() and not receipt.exists(),"not a fresh Johto Lab destination")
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
    profile = runner / "blue-mapid-jr02-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(), Path(__file__).with_name("johto_lab_windows_seam.rb").read_bytes()))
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
    need(witness.read_text() == nonce + ",1001,1000,1001,2", "wrong native terrain receipt")
    need(all(sha(p) == value for p,value in original.items()), "native run rewrote legacy map bytes")
    result = {"marker":"MAPID_JOHTO_JR02_NATIVE_GOLDENROD_R34_ROUNDTRIP_OK", "scenarios":[[1001,1000,1001]],
              "original_maps_unchanged":len(original), "scope":"two author terrains in disposable Windows stock; no legacy migration, NPC, installer or campaign",
              "commit":os.environ["GITHUB_SHA"]}
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(result["marker"])


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
