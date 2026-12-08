"""Walk the composed 6010 from the original start to its sealed school approach."""
from collections import deque
import json
import os
from pathlib import Path
import re
import secrets
import shutil

from alola_home_native import boot, inject, require, sha, snap
from alola_route_outskirts_compose import HEIGHT, ROAD, WIDTH, compose, school
from alola_outskirts_palette_audit import route_collision
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01S_NATIVE_OUTSKIRTS_WALK_OK"
BASE="ALOLA_AL01S_STOCK_BASELINE_OK"


DIRECTIONS={(-1,0):4,(1,0):6,(0,-1):8,(0,1):2}


def shortest(start, end, floor):
    queue=deque([start])
    previous={start:None}
    while queue and end not in previous:
        x,y=queue.popleft()
        for dx,dy in DIRECTIONS:
            p=(x+dx,y+dy)
            if p in floor and p not in previous:
                previous[p]=(x,y)
                queue.append(p)
    require(end in previous,f"no physical path from {start} to {end}")
    out=[end]
    while out[-1]!=start:
        out.append(previous[out[-1]])
    return list(reversed(out))


def route_and_steps(game, donor):
    from hashlib import sha256
    from alola_outskirts_palette_audit import audit
    ref=ROOT/"alola-layout-reference/qa/mapid_lab"
    audit(ref,donor)
    load=lambda name:json.loads((ref/name).read_text(encoding="utf8"))
    exterior=load("alola_outskirts_school_approach_layout.json")
    layers,walls,seals=compose(load("alola_route01_layout.json"),exterior,
                              load("alola_trainers_school_layout.json"))
    data=game/"Data"
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    sheet=loads((data/"Tilesets.rxdata").read_bytes())[slot]
    name=sheet.attrs["@tileset_name"].decode("ascii")
    sea=sheet.attrs["@autotile_names"][0].decode("ascii")
    require(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",name) and re.fullmatch(r"(?:[A-Za-z0-9]+_)*Sea",sea),
            "wrong staged Kanto palette names")
    require(sha256((game/"Graphics/Autotiles"/(sea+".png")).read_bytes()).hexdigest()==
            "abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0","stage Sea art changed")
    route_collision(sheet,(game/"Graphics/Tilesets"/(name+".png")).read_bytes(),
                    layers,walls,exterior["center_facade"])
    floor={(x,y) for y in range(HEIGHT) for x in range(WIDTH)}-walls
    start=(32,24)
    records=[]
    def segment(points):
        for (x,y),(nx,ny) in zip(points,points[1:]):
            require((nx,ny) in floor and (nx-x,ny-y) in DIRECTIONS,"blocked/noncardinal plan")
            records.append((1,DIRECTIONS[nx-x,ny-y],nx,ny))
    def blocked(pos, direction, target):
        require(target in seals and target in walls and pos in floor,"seal identity changed")
        records.append((0,direction,*pos))
    blocked(start,6,(33,24))
    to_north=shortest(start,(7,1),floor)
    segment(to_north)
    blocked((7,1),8,(7,0))
    segment(list(reversed(to_north)))
    segment(ROAD)
    to_center=shortest(ROAD[-1],(26,45),floor)
    segment(to_center)
    blocked((26,45),8,(26,44))
    to_school=shortest((26,45),(1,48),floor)
    segment(to_school)
    blocked((1,48),4,(0,48))
    segment(list(reversed(to_school)))
    segment(list(reversed(to_center)))
    segment(list(reversed(ROAD)))
    require(sum(row[0]==0 for row in records)==4 and records[-1][2:]==start,
            "sealed itinerary did not return")
    return school.map_bytes({"size":[WIDTH,HEIGHT]},layers,slot), records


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
    game=runner/"blue-alola-outskirts-walk-runtime"
    profile=runner/"blue-alola-outskirts-walk-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-outskirts-walk-native.json"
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
    payload,steps=route_and_steps(game,source)
    (data/"alola-outskirts-itinerary.txt").write_text(
        "".join(",".join(map(str,row))+"\n" for row in steps),encoding="ascii")
    payloads={6010:payload}
    walked=sum(row[0] for row in steps)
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
    boot(game,profile,"outskirts",f"{nonce},{CASE},6010,{walked},4",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed unexpectedly after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"native_steps":walked,"caps":4,"old_maps":len(stock),
        "preserved":True,"save_files":0,"event_persisted":False,"installed":False,
        "school_entry_opened":False,"native_warps":0},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
