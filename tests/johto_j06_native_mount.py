"""Pinned JR06 mount protections with a different, bounded and no-save Route30 probe."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE / 'mapid-source' / 'qa/mapid_lab'), str(SOURCE / 'mapid-source')]
from check_johto_j06_r30_through import MAP_IDS, CITY, ROUTE30, ROUTE31, seam
from check_johto_j19_official_terrain_receipt import archive_member, member
from johto_j19_dry_candidates import PBS_MEMBER, _author_edges, _surface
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


def run(stock, staged, stage_report, edge_file, graph_report, mesa, archive, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    stock = stock.resolve(strict=True)
    staged = staged.resolve(strict=True)
    archive = archive.resolve(strict=True)
    need(not archive.is_symlink() and sha(archive)==JOHTO_ARCHIVE_SHA256,"pin failure")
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
    seven = str(Path(os.environ["ProgramFiles"])/"7-Zip/7z.exe")
    palettes = loads(member(seven, archive, "Tilesets.rxdata"))
    author = _author_edges(archive_member(seven, archive, PBS_MEMBER))
    surfaces = {sid:_surface(loads(member(seven,archive,f"Map{sid:03d}.rxdata")),palettes) for sid in MAP_IDS}
    edges = [(s, t, seam(author,surfaces,s,t)) for s,t in [(CITY,ROUTE30),(ROUTE30,ROUTE31)]]
    need([len(x[2]) for x in edges]==[2,5],"unexpected candidate border points")
    lines = [",".join(map(str,(MAP_IDS[s],*item["border_a"],MAP_IDS[t],*item["border_b"])))
             for s,t,rows in edges for item in rows]
    (profile/"edges.txt").write_text("\n".join(lines)+"\n",encoding="ascii")
    scripts = stock / "Data/Scripts.rxdata"
    original_scripts = scripts.read_bytes()
    ruby=b"\n".join(Path(__file__).with_name(src).read_bytes() for src in
                    ["johto_j06_native_walk_graph.rb","johto_j06_native_probe.rb"])
    scripts.write_bytes(patch(original_scripts, ruby))
    nonce = secrets.token_hex(12)
    env = {k: v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=nonce,
               APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"localappdata"),
               USERPROFILE=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    try:
        with (profile/"probe.log").open("xb") as log:
            proc = subprocess.run([str(stock/"Game.exe")],cwd=stock,env=env,stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,timeout=210,check=False)
        witness=profile/"r30-native.txt"
        if proc.returncode!=0 or not witness.is_file():
            stage=profile/"stage.txt"
            raise RuntimeError("Route30 native observer did not finish: " +
                               (stage.read_text(errors="replace") if stage.is_file() else "engine did not reach Ruby"))
        token,*fields=witness.read_text().split(",")
        need(token==nonce and len(fields)==8,"unexpected bounded native trace")
        evidence=[]
        for j in range(0,len(fields),4):
            visited, steps, has_path, walked=map(int,fields[j:j+4])
            need(1<=visited<=3965 and 0<=steps<=3964 and has_path in (0,1) and walked in (0,1) and
                 (bool(steps) == bool(has_path)) and (not walked or 1<=steps<=240), "invalid observation")
            evidence.append(dict(visited=visited,steps=steps,native_route=bool(has_path),walked_rounded=bool(walked)))
        need(list((profile/"saves").iterdir())==[],"save file produced")
        need(all(sha(stock/rel)==digest for rel,digest in hashes.items()),"staged terrain, index or palette changed")
        need(all(sha(p)==digest for p,digest in original.items()),"stock map bytes changed")
        output=dict(marker="JOHTO_J06_R30_NATIVE_NO_SURF_OBSERVATION",native_terrain_only=True,
                    tested_ingresses=evidence, authored_border_points=lines, saves=0,
                    stock_maps_unchanged=len(original), commit=os.environ["GITHUB_SHA"])
        with receipt.open("x",encoding="utf-8") as f:
            f.write(json.dumps(output,indent=2)+"\n")
        print(json.dumps(output,separators=(",",":")),flush=True)
    finally:
        scripts.write_bytes(original_scripts)

if __name__ == "__main__":
    run(*(Path(a) for a in sys.argv[1:]))
