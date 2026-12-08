"""Test the two audited exterior thresholds with native touch in scratch only."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil

from alola_home_native import boot, inject, require, sha, snap
from alola_route_outskirts_compose import HEIGHT, ROAD, WIDTH, compose, main_route, school
from alola_outskirts_palette_audit import audit, route_collision
from alola_outskirts_walk_native import DIRECTIONS, shortest
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01T_NATIVE_SCHOOLYARD_ROUNDTRIP_OK"
BASE="ALOLA_AL01T_STOCK_BASELINE_OK"


def pair_and_steps(game, donor):
    from hashlib import sha256
    ref=ROOT/"alola-layout-reference/qa/mapid_lab"
    audit(ref,donor)
    load=lambda name:json.loads((ref/name).read_text(encoding="utf8"))
    outside=load("alola_outskirts_school_approach_layout.json")
    yard_doc=load("alola_trainers_school_layout.json")
    route,r_walls,seals=compose(load("alola_route01_layout.json"),outside,yard_doc)
    yard,y_walls=school.geometry(yard_doc)
    data=game/"Data"
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    tilesets=loads((data/"Tilesets.rxdata").read_bytes())
    sheet=tilesets[slot]
    name=sheet.attrs["@tileset_name"].decode("ascii")
    sea=sheet.attrs["@autotile_names"][0].decode("ascii")
    require(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",name) and
            re.fullmatch(r"(?:[A-Za-z0-9]+_)*Sea",sea),"wrong staged Kanto palette names")
    require(sha256((game/"Graphics/Autotiles"/(sea+".png")).read_bytes()).hexdigest()==
            "abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0","stage Sea art changed")
    art=(game/"Graphics/Tilesets"/(name+".png")).read_bytes()
    r_gate,y_gate=(0,48),(17,28)
    require(seals.pop(r_gate)=="School west exit" and r_gate in r_walls and y_gate in y_walls and
            yard_doc["anchors"]["route_approach"]==[17,27],"exterior seals differ in source")
    # Exactly two tiles changed, in fresh in-memory candidate arrays only.
    for layers,walls,width,(x,y) in (
            (route,r_walls,WIDTH,r_gate),(yard,y_walls,yard_doc["size"][0],y_gate)):
        idx=x+y*width
        require(layers[1][idx]==main_route.TREE and layers[2][idx]==0,"unexpected threshold tree")
        layers[0][idx], layers[1][idx]=main_route.D,0
        walls.remove((x,y))
    route_collision(sheet,art,route,r_walls,outside["center_facade"])
    school.audit_palette(game,tilesets,slot,yard_doc,yard,y_walls)
    require(set(seals)<r_walls and (17,10) in y_walls,"an unrelated door was opened")
    r_floor={(x,y) for y in range(HEIGHT) for x in range(WIDTH)}-r_walls
    w,h=yard_doc["size"]
    y_floor={(x,y) for y in range(h) for x in range(w)}-y_walls
    paths={
        "route": ROAD+shortest(ROAD[-1],(1,48),r_floor)[1:],
        "yard": shortest((17,27),(17,11),y_floor)
    }
    records={}
    for label,path in paths.items():
        records[label]=[(DIRECTIONS[(nx-x,ny-y)],nx,ny) for (x,y),(nx,ny) in zip(path,path[1:])]
    return {6010:school.map_bytes({"size":[WIDTH,HEIGHT]},route,slot),
            6030:school.map_bytes(yard_doc,yard,slot)}, records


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
    game=runner/"blue-alola-schoolyard-transit-runtime"
    profile=runner/"blue-alola-schoolyard-transit-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-schoolyard-transit-native.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385 and "map278.rxdata" in original_hash,"baseline mismatch")
    shutil.copytree(original,game)
    data=game/"Data"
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
    require(set(stock)==set(original_hash) and len(old)==385 and not ({6010,6027}&set(old)),
            "an existing owner would be replaced")
    require(276 in old and not ({6010,6030,6000,6027,6028}&set(old)),
            "existing IDs would be overwritten or an external exit was found")
    payloads,steps=pair_and_steps(game,source)
    for label,rows in steps.items():
        (data/f"alola-schoolyard-{label}.txt").write_text(
            "".join(",".join(map(str,row))+"\n" for row in rows),encoding="ascii")
    walked=2*sum(len(rows) for rows in steps.values())
    index=dict(old)
    issued={}
    for offset,(mid,blob) in enumerate(sorted(payloads.items()),1):
        result=data/f"Map{mid:03}.rxdata"
        with result.open("xb") as out:
            out.write(blob)
        issued[result.name.casefold()]=sha(result)
        index[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {mid}".encode("ascii"),
          "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+offset,
          "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    require(loads(infos.read_bytes())==index,"baseline MapInfos changed")
    boot(game,profile,"schoolyard",f"{nonce},{CASE},6010,6030,{walked},2,2",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed unexpectedly after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"native_steps":walked,"caps_walked":2,"old_maps":len(stock),
        "preserved":True,"save_files":0,"event_persisted":False,"installed":False,
        "school_interior_opened":False,"town_story_gate_tested":False,"native_warps":2},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
