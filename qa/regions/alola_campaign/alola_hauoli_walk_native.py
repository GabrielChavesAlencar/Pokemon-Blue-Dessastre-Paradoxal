"""Walk the original authored Hau'oli beachfront candidate on Windows."""
from collections import deque
import json
import os
from pathlib import Path
import re
import secrets
import shutil

from alola_home_native import boot, inject, require, sha, snap
import alola_hauoli_beachfront as city
from alola_trainers_school import map_bytes
from registry import parse
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01X_NATIVE_HAUOLI_BEACH_WALK_OK"
BASE="ALOLA_AL01X_STOCK_BASELINE_OK"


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


def beach_and_steps(game, donor):
    from hashlib import sha256
    from server.ruby_marshal import text
    ref=ROOT/"alola-layout-reference/qa/mapid_lab"
    doc=json.loads((ref/"alola_hauoli_beachfront_layout.json").read_text(encoding="utf8"))
    city.verify_owner(parse((LAB/"extended_registry.json").read_bytes()),
                      json.loads((LAB/"alola_lab_candidate.json").read_text(encoding="utf8")))
    layers,walls,summary=city.geometry(doc)
    city.source_proof(donor,doc,layers,walls)
    data=game/"Data"
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    palette=loads((data/"Tilesets.rxdata").read_bytes())[slot].attrs
    sheet=text(palette["@tileset_name"])
    sea=text(palette["@autotile_names"][1])
    require(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",sheet) and
            re.fullmatch(r"(?:[A-Za-z0-9]+_)*Sea without shore",sea),"wrong staged Kanto coast names")
    for key,digest in city.PALETTE_HASHES.items():
        blob=(game/"Graphics/Tilesets"/(sheet+".png")).read_bytes() if key=="art" else palette[key].data
        require(sha256(blob).hexdigest()==digest,"staged beach tile table changed: "+key)
    require(sha256((game/"Graphics/Autotiles"/(sea+".png")).read_bytes()).hexdigest()==city.SEA_SHA,
            "staged water differs from the authenticated proof")
    w,h=doc["size"]
    floor={(x,y) for y in range(h) for x in range(w)}-walls
    a={k:tuple(p) for k,p in doc["anchors"].items()}
    records=[]
    def walk(left,right):
        p=shortest(a[left],a[right],floor)
        records.extend((1,DIRECTIONS[(nx-x,ny-y)],nx,ny) for (x,y),(nx,ny) in zip(p,p[1:]))
    def closed(anchor,direction,point):
        require(point in walls,"unexpected city cap opening")
        records.append((0,direction,*a[anchor]))
    closed("east_road",6,(41,10))
    walk("east_road","west_road")
    closed("west_road",4,(0,10))
    walk("west_road","street_center")
    walk("street_center","ramp_head")
    walk("ramp_head","ramp_foot")
    walk("ramp_foot","sand_view")
    walk("sand_view","sea_stop")
    closed("sea_stop",2,(19,24))
    walk("sea_stop","ramp_foot")
    walk("ramp_foot","ramp_head")
    walk("ramp_head","east_road")
    require(records[-1][2:]==a["east_road"] and sum(row[0]==0 for row in records)==3 and
            summary["installed"] is False,"unsealed beach fixture")
    return map_bytes(doc,layers,slot),records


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
    game=runner/"blue-alola-hauoli-walk-runtime"
    profile=runner/"blue-alola-hauoli-walk-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-hauoli-walk-native.json"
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
    require(set(stock)==set(original_hash) and len(old)==385 and not ({6001,6010,6027}&set(old)),
            "an existing owner would be replaced")
    require(276 in old and not ({6001,6010,6030,6000,6027,6028}&set(old)),
            "existing IDs would be overwritten or an external exit was found")
    payload,steps=beach_and_steps(game,source)
    (data/"alola-hauoli-itinerary.txt").write_text(
        "".join(",".join(map(str,row))+"\n" for row in steps),encoding="ascii")
    payloads={6001:payload}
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
    boot(game,profile,"hauoli",f"{nonce},{CASE},6001,{walked},3",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed unexpectedly after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"native_steps":walked,"caps":3,"old_maps":len(stock),
        "preserved":True,"save_files":0,"event_persisted":False,"installed":False,
        "hauoli_story_access_opened":False,"native_warps":0},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
