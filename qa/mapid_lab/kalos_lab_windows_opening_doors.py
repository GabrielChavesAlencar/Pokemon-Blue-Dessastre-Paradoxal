import hashlib
from inspect import signature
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
ART = re.compile(r"Graphics/(?:Autotiles|Tilesets)/QA_Kalos_Win_[A-Za-z0-9_ ]+\.png\Z")
from projection import map_file
from windows_boot import DONOR, need, patch

IDS = set(range(5000,5011))
MARKER = "MAPID_KALOS_KLR04_NATIVE_11_MAPS_20_PASSAGES_OK"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stage(stock, source, verified, staged):
    """Project the 20 authored opening doors, without running Game.exe."""
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()
         == "20205a1ef79766b783b72add9989741ad46c3888","wrong Kalos source commit")
    sys.path[:0] = [str(source/"qa"/"kalos_fossil_windows"),str(source/"scripts"/"regions"),str(source)]
    import standalone
    import kalos_opening_bundle as bundle
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,bundle)),
         "source imports escaped the pinned checkout")
    sheets,graphics,tiles = standalone.palettes(verified,loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    candidate = json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_text(encoding="utf-8"))
    need(candidate["source"] == "20205a1ef79766b783b72add9989741ad46c3888","wrong candidate pin")
    entries = [r for r in candidate["maps"] if r["opening"]]
    opening = bundle.opening_layouts()
    # Use the same fully enabled layout source as the inventory. Later authored
    # geometry updates (such as Santalune) can change tiles even in the opener.
    catalog = bundle.opening_layouts(**dict.fromkeys(signature(bundle.opening_layouts).parameters, True))
    need(set(opening)=={r["symbol"] for r in entries} and set(opening)<=set(catalog)
         and {r["id"] for r in entries}==IDS and len(entries)==len(IDS),"opening layout scope drift")
    expected = set(bundle.EDGES) | {(b,a) for a,b in bundle.EDGES}
    need(len(expected)==20, "opening passage count drift")
    layouts = {name: dict(catalog[name], links={
        target: port for target,port in catalog[name]["links"].items()
        if (name,target) in expected
    }) for name in opening}
    need({(a,b) for a,r in layouts.items() for b in r["links"]}==expected,
         "missing original reciprocal opening passage")
    ids = {r["symbol"]:r["id"] for r in entries}
    roads = ("QUARTO","TERREO","VANIVILLE","R01","AQUACORDE","R02","FLORESTA","R03","SANTALUNE")
    route = (*roads,"CENTRO","SANTALUNE","GINASIO",*reversed(roads))
    journey = [ids[n] for n in route]
    need(len(journey)==21 and set(zip(route,route[1:]))==expected,"incomplete opening itinerary")
    doors = []
    staged.mkdir()
    arts=dict(graphics)
    need(all(ART.fullmatch(rel) for rel in arts),"unexpected external graphic")
    index = loads((stock/"Data/MapInfos.rxdata").read_bytes())
    need(len(index)==207 and not IDS.intersection(index),"existing IDs conflict with opening")
    for row in entries:
        n, name = row["id"], row["symbol"]
        spec = layouts[name]
        grid = spec["local_tile_slots"]
        digest = hashlib.sha256(json.dumps(grid,separators=(",",":")).encode()).hexdigest()
        need(digest==row["geometry_sha256"] and [len(grid[0]),len(grid)]==[row["width"],row["height"]]
             and spec["kanto_map_role"]==row["palette_role"], "registered opening geometry mismatch: "+name)
        obj, walkable = bundle.native_map(spec,sheets[spec["kanto_map_role"]])
        need(walkable and not obj.attrs["@events"] and not obj.attrs["@encounter_list"],
             "missing passable terrain or nonterrain data: "+name)
        for port in bundle.ports_for(name, layouts, walkable):
            event, target = port["event"], port["target"]
            x,y = port["trigger"]
            page = bundle.event_page(warp=(ids[target],*port["arrival"]),touch=True)
            cmd = page.attrs["@list"][0].attrs
            need(cmd["@code"]==201,"not a native player transfer")
            cmd["@parameters"][4] = port["arrival_direction"]
            obj.attrs["@events"][event] = bundle.ruby("RPG::Event", id=event,
                name=b"QA Kalos opening passage", x=x, y=y, pages=[page])
            doors.append({"source":n, "destination":ids[target], "event":event,
                          "threshold":[x,y], "arrival":list(port["arrival"]),
                          "direction":port["arrival_direction"]})
        arts["Data/"+map_file(n)] = bundle.serialize(obj,bundle.EVENT_CLASSES)
        index[n] = bundle.ruby("RPG::MapInfo",name=bundle.LABELS[name].encode("ascii"),
                               parent_id=0,order=n,expanded=False,scroll_x=0,scroll_y=0)
    arts["Data/MapInfos.rxdata"] = bundle.serialize(index)
    arts["Data/Tilesets.rxdata"] = tiles
    need(len(doors)==20,"missing projected opening exits")
    spawn = [ids["QUARTO"], *layouts["QUARTO"]["new_game_spawn"]]
    cfg = {"ids":sorted(IDS),"doors":doors,"journey":journey,"spawn":spawn}
    def ruby_keys(obj):
        if isinstance(obj,list):
            return [ruby_keys(v) for v in obj]
        if isinstance(obj,dict):
            return {key.encode("ascii"):ruby_keys(v) for key,v in obj.items()}
        return obj
    arts["Data/blue-mapid-klr04-config.dat"] = bundle.serialize(ruby_keys(cfg))
    for rel, data in arts.items():
        path=staged/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
    hashes={rel:sha(staged/rel) for rel in arts}
    return hashes, cfg


def run(stock, archive, mesa, source, seven, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    stock = stock.resolve(strict=True)
    source = source.resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         stock.parent == runner and stock.name == "blue-mapid-donor" and not receipt.exists(),
         "not isolated Windows QA")
    for repo, pin in ((stock, DONOR), (source, "20205a1ef79766b783b72add9989741ad46c3888")):
        need(subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip() == pin,
             "unexpected immutable source revision")
    from kalos_lab_windows_terrains import standalone_source
    verified = standalone_source(archive,runner/"blue-mapid-klr04-frlg",seven,source)
    staged=runner/"blue-mapid-klr04-terrain"
    hashes,cfg=stage(stock,source,verified,staged)
    journey=cfg["journey"]
    doors=cfg["doors"]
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
    need(not receipt.exists(),"not a fresh Kalos Lab destination")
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
    profile = runner / "blue-mapid-klr04-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(), Path(__file__).with_name("kalos_lab_native_opening_doors.rb").read_bytes()))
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
        raise RuntimeError(f"Kalos opening native setup failed ({rc}): " +
                           (state.read_text(encoding="utf-8",errors="replace") if state.is_file() else "no stage"))
    proof = witness.read_text().split(",")
    need(proof[:22]==[nonce,*map(str,journey)] and len(proof)==42
         and all(v.isdecimal() and int(v)>0 for v in proof[22:]),"native traversal witness mismatch")
    steps=sum(map(int,proof[22:]))
    auto_rows=sorted((profile/"saves").iterdir())
    autos=[x.name for x in auto_rows]
    need(autos==(profile/"autosaves.txt").read_text().splitlines() and
         all(x.is_file() and not x.is_symlink() and x.stat().st_size>100 and
             re.fullmatch(r"Auto [1-9]\d*\.(?:rxdata|sav)(?:\.bak|\.backup)?",x.name,re.I) for x in auto_rows),
         "unexpected disposable save output: "+repr(autos))
    need(all(sha(p)==v for p,v in original.items()) and
         all(sha(stock/rel)==digest for rel,digest in hashes.items()),
         "native stage changed a protected map or staged file")
    result={"marker":MARKER, "loaded_ids":sorted(IDS),"authored_terrains_loaded":11,
            "stock_maps_unchanged":len(original), "campaign_events_tested":False,
            "native_transfers":20,"native_steps":steps,
            "manual_save_created":False,"disposable_autosaves":autos,"commit":os.environ["GITHUB_SHA"]}
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(MARKER,"maps=11 transfers=20 stock_unchanged=207 steps="+str(steps))

if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
