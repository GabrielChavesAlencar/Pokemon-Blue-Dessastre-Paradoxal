"""JR06b: check the exact staged Johto candidate in disposable Windows Actions."""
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
from johto_lab_package import CONTROL, ASSET
from windows_boot import DONOR, need, patch

from johto_lab_compose import MARKER as STAGED
from johto_lab_connections import MARKER as GRAPH
from compose_audit import JOHTO_ARCHIVE_SHA256
from projection import map_file

IDS = set(range(1000,1074))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(stock, staged, stage_report, edge_file, graph_report, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    stock = stock.resolve(strict=True)
    staged = staged.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         stock.parent == staged.parent == runner and stock.name == "blue-mapid-donor",
         "not isolated Windows QA")
    need(subprocess.check_output(["git", "-C", str(stock), "rev-parse", "HEAD"], text=True).strip() == DONOR,
         "unexpected donor revision")
    proof = json.loads(stage_report.read_text(encoding="utf-8"))
    graph = json.loads(graph_report.read_text(encoding="utf-8"))
    need(proof["marker"]==STAGED and proof["author_sha256"]==JOHTO_ARCHIVE_SHA256 and
         proof["reindexed"]==74 and proof["legacy_aliases"]==[] and
         graph["marker"]==GRAPH and graph["edges"]==42 and graph["extended_pbs_sha256"]==sha(edge_file),
         "unexpected candidate report or connection digest")
    hashes=proof["sha256_files"]
    actual={p.relative_to(staged).as_posix() for p in staged.rglob("*") if p.is_file() or p.is_symlink()}
    needed=CONTROL|{f"Data/{map_file(i)}" for i in IDS}
    need(set(hashes)==actual and needed<=actual and
         all(ASSET.fullmatch(name) for name in actual-needed) and
         len(actual)==len({n.casefold() for n in actual}), "wrong mount inventory")
    for rel,digest in hashes.items():
        src=staged/rel
        need(not src.is_symlink() and src.resolve().is_relative_to(staged) and
             re.fullmatch(r"[a-f0-9]{64}",digest) and sha(src)==digest, f"mount digest mismatch: {rel}")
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
    conn = stock / "Data/blue-lab-jr06b-connections.txt"
    need(not conn.exists() and not receipt.exists(),"not a fresh Johto Lab destination")
    for rel in hashes:
        dst = stock / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(staged / rel, dst)
    need(all(sha(p) == value for p,value in original.items()), "legacy map bytes changed")
    shutil.copyfile(edge_file,conn)
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        path = mesa / "x64" / name
        if path.is_file():
            shutil.copy2(path, stock / name)
    need((stock / "opengl32.dll").is_file(), "verified renderer missing")
    profile = runner / "blue-mapid-jr06b-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(), Path(__file__).with_name("johto_lab_native_batch.rb").read_bytes()))
    nonce = secrets.token_hex(12)
    env = {k: v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=nonce,
               APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"localappdata"),
               USERPROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    def launch(mode,witness,want):
        stage=profile/"stage.txt"
        with (profile/(mode+".log")).open("xb") as log:
            try:
                rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,
                                  env=dict(env,BLUE_MAPID_JOHTO_JR07_MODE=mode),stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,timeout=180,check=False).returncode
            except subprocess.TimeoutExpired:
                rc="timeout"
        target=profile/witness
        if rc!=0 or not target.is_file():
            reason=stage.read_text(errors="replace") if stage.is_file() else "no stage"
            raise RuntimeError(f"Johto native {mode} failed ({rc}): {reason}")
        need(target.read_text()==nonce+want,"unexpected Johto native witness")

    launch("seed","terrain.txt",",42,74,1001,1000,1001,1039,1040,1039")
    slot=profile/"saves/File A.rxdata"
    need(slot.is_file() and not slot.is_symlink() and slot.stat().st_size>100,"missing disposable slot")
    slot_sha=sha(slot)
    disk=stock/"Data/Map1000.rxdata"
    need(sha(disk)!=hashes["Data/Map1000.rxdata"],"disk-only event was not persisted before cold start")
    launch("reload","reload.txt",",1000,31,46,912")
    need(sha(slot)==slot_sha and list((profile/"saves").iterdir())==[slot],"cold reload altered slot bytes")
    shutil.copyfile(staged/"Data/Map1000.rxdata",disk)
    need(all(sha(stock/rel)==digest for rel,digest in hashes.items()),"staged terrain or palette changed")
    need(all(sha(p) == value for p,value in original.items()), "native run rewrote legacy map bytes")
    result = {"marker":"MAPID_JOHTO_JR06B_NATIVE_74_LOADS_42_CONNECTIONS_TWO_SEAMS_OK",
              "compiled_connections":42, "native_loads":74, "scenarios":[[1001,1000,1001],[1039,1040,1039]],
              "original_maps_unchanged":len(original), "scope":"terrain and compiled connections in disposable Windows stock; not 74 walked maps or campaign",
              "commit":os.environ["GITHUB_SHA"]}
    result["cold_reload"]={"map":1000,"xy":[31,46],"disk_only_event":912,"save_unchanged":True}
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(result["marker"])
    print("MAPID_JOHTO_JR07_NATIVE_COLD_SAVE_1000_DISK_OK")


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
