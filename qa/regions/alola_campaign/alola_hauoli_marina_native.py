"""Exercise the composed Hauoli marina apron and quay in Game.exe, only in disposable Actions QA."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil

import alola_hauoli_beachfront as beach
from alola_hauoli_marina_compose import WIDTH, HEIGHT, CITY_OFFSET, CIVIC_OFFSET, MARINA_OFFSET, CONNECTION, add_marina, shift
from alola_home_native import boot, inject, path, require, sha, snap
from al00_baseline import LAB, ROOT, check
from registry import parse
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01AE_NATIVE_HAUOLI_MARINA_OK"
BASE="ALOLA_AL01AE_STOCK_BASELINE_OK"
SOURCE_SHA="b8f99e62c5d2ad84742d15fa588004d750cf9e4862ac244c9e18122b150015fc"


def city_and_steps(game, source):
    refs={part:ROOT/f"alola-{part}-reference/qa/mapid_lab" for part in ("beach","shopping","civic","marina")}
    coast,city,civic,marina=[json.loads((refs[part]/f"alola_hauoli_{name}_layout.json").read_text(encoding="utf8"))
                for part,name in (("beach","beachfront"),("shopping","shopping"),("civic","civic"),("marina","marina"))]
    beach.verify_owner(parse((LAB/"extended_registry.json").read_bytes()),
                       json.loads((LAB/"alola_lab_candidate.json").read_text(encoding="utf8")))
    layers,walls,_=add_marina(coast,city,civic,marina,source)
    doc={"size":[WIDTH,HEIGHT]}
    proof=beach.source_proof(source,doc,layers,walls)
    require(proof["authored_map_sha256"]==SOURCE_SHA,"city geometry differs from certified source")
    data=game/"Data"
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    palette=loads((data/"Tilesets.rxdata").read_bytes())[slot].attrs
    basename=palette["@tileset_name"].decode("ascii")
    water=palette["@autotile_names"][1].decode("ascii")
    require(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",basename) and
            re.fullmatch(r"(?:[A-Za-z0-9]+_)*Sea without shore",water),
            "staged renderer does not use the approved Outside palette")
    for tag,want in beach.PALETTE_HASHES.items():
        actual=sha(game/"Graphics/Tilesets"/(basename+".png")) if tag=="art" else sha256(palette[tag].data).hexdigest()
        require(actual==want,"staged palette differs: "+tag)
    require(sha(game/"Graphics/Autotiles"/(water+".png"))==beach.SEA_SHA,"staged sea art differs")

    start=shift(shift(civic["anchors"]["marina_stand"],CIVIC_OFFSET),CITY_OFFSET)
    require(start==(43,25),"native start anchor changed")
    floor={(x,y) for y in range(HEIGHT) for x in range(WIDTH)}-walls
    position=start
    rows=[]
    def go(target):
        nonlocal position
        rows.extend(path(position,target,floor))
        position=target
    def blocked(direction,target):
        require(target in walls,"negative check has no blocker")
        rows.append((0,direction,*position))
    anchors={name:shift(seat,MARINA_OFFSET) for name,seat in marina["anchors"].items()}
    go(anchors["city_road_stand"])
    go(anchors["terminal_stand"])
    blocked(8,(13,37))
    go((29,40))
    blocked(2,(29,41))
    go(anchors["east_ramp_head"])
    go(anchors["east_ramp_foot"])
    go(anchors["quay_stop"])
    blocked(2,(31,51))
    go(anchors["east_ramp_foot"])
    go(anchors["east_ramp_head"])
    go(anchors["city_road_stand"])
    go(start)
    ordered=[*((x,25) for x in range(42,33,-1)),(34,26)]
    traversed=[(x,y) for allow,_,x,y in rows if allow and (x,y) in CONNECTION]
    ramp=[(x,y) for allow,_,x,y in rows if allow and y in (41,42) and x in range(30,33)]
    require(traversed==ordered+ordered[::-1],"city and marina connector must be traced both ways")
    require(ramp==[(31,41),(31,42),(31,42),(31,41)],"quay must be reached via the central ramp")
    return beach.map_bytes(doc,layers,slot),rows


def main():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-alola-campaign-unified",
            "runner/branch only; no personal data")
    read_json=lambda p:json.loads(p.read_text(encoding="utf8"))
    check(read_json(LAB/"alola_lab_candidate.json"),read_json(LAB/"extended_registry.json"))
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    legacy=(ROOT/"alola-native-harness").resolve(strict=True)
    source=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(legacy.parent==ROOT and source.is_relative_to(legacy),"bad checkout/source")
    game=runner/"blue-alola-hauoli-marina-runtime"
    profile=runner/"blue-alola-hauoli-marina-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-hauoli-marina-native.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385 and "map278.rxdata" in original_hash,"baseline mismatch")
    shutil.copytree(original,game)
    data=game/"Data"
    require(snap(data)==original_hash,"initial scratch copy differs from pinned harness")
    for d in ("appdata","local","home","saves"):
        (profile/d).mkdir(parents=True)
    for renderer in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=runner/"blue-alola-home6027-mesa/x64"/renderer
        if src.is_file():
            shutil.copy2(src,game/renderer)
    require((game/"opengl32.dll").is_file(),"no checked Windows renderer")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/"alola_home_native.rb")
    shutil.copy2(legacy/"qa/mapid_lab/alola_seam_iki_diagnose.rb",data/"alola_seam_iki_diagnose.rb")
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_ALOLA_HOME6027_PROFILE=str(profile),BLUE_ALOLA_HOME6027_NONCE=nonce,
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    boot(game,profile,"baseline",f"{nonce},{BASE},278",env,2)
    stock=snap(data)
    infos=data/"MapInfos.rxdata"
    old=loads(infos.read_bytes())
    original_palette=sha(data/"Tilesets.rxdata")
    # Game.start_new may normalize maps in the scratch copy before we mount
    # the city. Inventory must remain identical, then bytes must stay fixed.
    require(set(stock)==set(original_hash),"stock boot changed the map inventory")
    require(len(old)==385 and not ({6001,6010,6027}&set(old)),
            "stock MapInfos changed inventory size or claimed an Alola ID")
    boot_changed=sorted(name for name in stock if stock[name]!=original_hash[name])
    print("ALOLA_AL01AE_STOCK_BOOT_MAP_REWRITES",json.dumps(boot_changed))
    require(276 in old and not ({6001,6010,6030,6000,6027,6028}&set(old)),
            "existing IDs would be overwritten or an external exit was found")
    blob,rows=city_and_steps(game,source)
    (data/"alola-hauoli-marina.txt").write_text(
        "".join(",".join(map(str,row))+"\n" for row in rows),encoding="ascii")
    walked=sum(row[0] for row in rows)
    blocked=len(rows)-walked
    require(blocked==3,"negative coverage changed")
    index=dict(old)
    mid=6001
    result=data/"Map6001.rxdata"
    with result.open("xb") as out:
        out.write(blob)
    issued={result.name.casefold():sha(result)}
    index[mid]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] 6001 marina",
      "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+1,
      "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    require(loads(infos.read_bytes())==index,"baseline MapInfos changed")
    boot(game,profile,"hauoli_marina",f"{nonce},{CASE},6001,{walked},3,0",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"map_id":mid,"native_steps":walked,
        "internal_seam_crossings":2,"sealed_terminal":True,"embarkation":False,"ramp_crossings":2,"blocked_probes":blocked,"old_maps":len(stock),
        "save_files":0,"native_warps":0,"stock_boot_map_rewrites":boot_changed,
        "baseline_preserved_after_mount":True,"installed":False},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
