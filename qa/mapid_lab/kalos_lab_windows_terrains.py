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

BLOCK = set(range(5000,5165))
CFG = 'Data/blue-mapid-klr05-ids.txt'
MARKER = "MAPID_KALOS_KLR05_NATIVE_AUTHORED_TERRAIN_LOADS_OK"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stage(stock, source, verified, staged):
    """Rebuild pinned Kalos terrain in scratch using authenticated extracted assets."""
    need(subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
         == "20205a1ef79766b783b72add9989741ad46c3888", "unexpected immutable Kalos revision")
    sys.path[:0] = [str(source/"qa"/"kalos_fossil_windows"),str(source/"scripts"/"regions"),str(source)]
    import standalone
    import kalos_opening_bundle as bundle
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,bundle)),
         "source imports escaped the pinned checkout")
    sheets,graphics,tiles = standalone.palettes(verified,loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    candidate = json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_text(encoding="utf-8"))
    need(candidate["source"] == "20205a1ef79766b783b72add9989741ad46c3888","wrong candidate pin")
    entries = candidate["maps"]
    layouts = bundle.opening_layouts(**dict.fromkeys(signature(bundle.opening_layouts).parameters, True))
    need(set(layouts)=={r["symbol"] for r in entries} and {r["id"] for r in entries}==BLOCK
         and len(entries)==len(BLOCK),"Kalos layout scope drift")
    staged.mkdir()
    arts=dict(graphics)
    need(all(ART.fullmatch(rel) for rel in arts),"unexpected external graphic")
    index = loads((stock/"Data/MapInfos.rxdata").read_bytes())
    need(len(index)==207 and not BLOCK.intersection(index),"existing IDs conflict with Kalos")
    original_tiles = loads((verified/"Data/Tilesets.rxdata").read_bytes())
    source_roles = {role:int(role) for role in sheets}
    IDS, pending, details = set(), {}, {}
    for row in entries:
        n, name = row["id"], row["symbol"]
        spec = layouts[name]
        grid = spec["local_tile_slots"]
        digest = hashlib.sha256(json.dumps(grid,separators=(",",":")).encode()).hexdigest()
        need(digest==row["geometry_sha256"] and [len(grid[0]),len(grid)]==[row["width"],row["height"]]
             and spec["kanto_map_role"]==row["palette_role"], "registered geometry mismatch: "+name)
        # Match the immutable original builder's terrain adapters before
        # substituting the corresponding cloned canonical palette ID.
        try:
            if spec.get("automatic_cave_palette"):
                spec=bundle.connection.adapt_cave(verified,source_roles,original_tiles,spec,bundle.read_inside)
            if name==bundle.frost_cavern.ICE_AREA:
                spec,sheet,_=bundle.frost_cavern.ice_layout(
                    spec,verified,source_roles,original_tiles,bundle.read_inside,bundle.read_sheet)
            else:
                sheet=bundle.read_sheet(verified,source_roles,original_tiles,spec)
            if name==bundle.final_routes.WATERFALL_AREA:
                spec,sheet,state=bundle.final_routes.waterfall_layout(spec,sheet,original_tiles,verified,bundle.read_inside)
                details[name]=state["status"]
            water = (bundle.azure_bay.sea_cells(name) or bundle.laverre_trail.water_cells(name)
                     or bundle.couriway.water_cells(name) or bundle.snowbelle_approach.water_cells(name)
                     or bundle.pokemon_village.water_cells(name))
            if name=="R12_OESTE":
                spec,sheet,_=bundle.route12_surf.water_layout(spec,sheet,original_tiles,verified,bundle.read_inside)
            elif water or name==bundle.kiloude_rival.POND:
                spec,sheet,_=bundle.route12_surf.water_layout(spec,sheet,original_tiles,verified,bundle.read_inside,
                                                            cells=water or bundle.kiloude_rival.WATER)
            clone=sheets[spec["kanto_map_role"]]
            need(sheet[1:3]==clone[1:3] and sheet[4:]==clone[4:],"original palette and packaged clone differ")
            obj, walkable = bundle.native_map(spec,(clone[0],*sheet[1:]))
            need(walkable and not obj.attrs["@events"] and not obj.attrs["@encounter_list"],
                 "missing dry tiles or nonterrain data")
        except ValueError as e:
            pending[name]={"id":n,"reason":str(e)}
            continue
        IDS.add(n)
        arts["Data/"+map_file(n)] = bundle.serialize(obj,bundle.EVENT_CLASSES)
        index[n] = bundle.ruby("RPG::MapInfo",name=name.encode("ascii"),
                               parent_id=0,order=n,expanded=False,scroll_x=0,scroll_y=0)
    need(set(range(5000,5011))<=IDS and IDS|{v["id"] for v in pending.values()}==BLOCK
         and len(IDS)+len(pending)==len(BLOCK), "incomplete registered map accounting")
    for name,row in sorted(pending.items()):
        print("KALOS_TERRAIN_PENDING",name,row["id"],row["reason"],flush=True)
    arts[CFG] = ",".join(map(str,sorted(IDS))).encode("ascii")
    arts["Data/MapInfos.rxdata"] = bundle.serialize(index)
    arts["Data/Tilesets.rxdata"] = tiles
    for rel, data in arts.items():
        path=staged/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
    hashes={rel:sha(staged/rel) for rel in arts}
    return IDS, pending, details, hashes


def standalone_source(archive, output, seven, source):
    sys.path[:0]=[str(source/"qa"/"kalos_fossil_windows"),str(source/"scripts"/"regions"),str(source)]
    import standalone
    need(Path(standalone.__file__).resolve().is_relative_to(source),"foreign Kalos extraction code")
    return standalone.extract(archive,output,seven)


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
    verified=standalone_source(archive, runner/"blue-mapid-klr05-frlg", seven, source)
    staged=runner/"blue-mapid-klr05-terrain"
    IDS, pending, details, hashes = stage(stock, source, verified, staged)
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
    profile = runner / "blue-mapid-klr05-profile"
    profile.mkdir()
    for name in ("appdata", "localappdata", "saves"):
        (profile / name).mkdir()
    scripts = stock / "Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(), Path(__file__).with_name("kalos_lab_native_terrains.rb").read_bytes()))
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
    need(witness.read_text() == ",".join([nonce, *map(str,sorted(IDS))]),"native witness mismatch")
    need(not list((profile/"saves").iterdir()) and all(sha(p)==v for p,v in original.items()) and
         all(sha(stock/rel)==digest for rel,digest in hashes.items()),
         "native stage changed a map/file or created a save")
    result={"marker":MARKER, "loaded_ids":sorted(IDS),"authored_terrains_loaded":len(IDS), "pending":pending,"adaptation_notes":details,
            "stock_maps_unchanged":len(original), "campaign_events_tested":False,
            "save_created":False,"commit":os.environ["GITHUB_SHA"]}
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(MARKER,f"terrain_loads={len(IDS)} pending={len(pending)} stock_unchanged=207 transfers=0")

if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
