"""Validate the native story-gated transfer to the fully composed Hauoli map."""
from hashlib import sha256
import re
import struct
import zlib
import json
import os
from pathlib import Path
import secrets
import shutil

import alola_hauoli_beachfront as beach
from alola_hauoli_marina_compose import WIDTH, HEIGHT, add_marina
from alola_home_native import boot, inject, path, require, sha, snap
from alola_outskirts_palette_audit import audit, route_collision
from alola_route_outskirts_compose import HEIGHT as ROUTE_H, WIDTH as ROUTE_W, compose as route_compose, main_route, school
from alola_trainers_school import map_bytes
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01AK_NATIVE_YARD_ROUTE_CITY_OK"
BASE="ALOLA_AL01G_STOCK_BASELINE_OK"
STOCK_COUNT=385


def blank_probe_sprite(path):
    # App-owned transparent 4x4 spritesheet; no Kanto or Blue art is copied.
    def chunk(name, raw):
        return struct.pack(">I",len(raw))+name+raw+struct.pack(">I",zlib.crc32(name+raw))
    dims=32
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">2I5B",dims,dims,8,6,0,0,0))
    png+=chunk(b"IDAT",zlib.compress(bytes(dims*(1+dims*4))))+chunk(b"IEND",b"")
    with path.open("xb") as f:
        f.write(png)


def blank_map(size, valid_database_slot):
    w,h=size
    zero=[0]*(w*h)
    return map_bytes({"size":size}, (zero,zero,zero), valid_database_slot)


def authentic_hauoli(game,donor):
    parts=(("beach","beachfront"),("shopping","shopping"),("civic","civic"),("marina","marina"))
    docs=[json.loads((ROOT/f"alola-{part}-reference/qa/mapid_lab/alola_hauoli_{name}_layout.json")
                     .read_text(encoding="utf8")) for part,name in parts]
    layers,walls,_=add_marina(*docs,donor)
    size={"size":[WIDTH,HEIGHT]}
    proof=beach.source_proof(donor,size,layers,walls)
    require(proof["authored_map_sha256"]=="b8f99e62c5d2ad84742d15fa588004d750cf9e4862ac244c9e18122b150015fc",
            "not the four-sector Hauoli already proven in the engine")
    require((177,35) in walls and {(176,35),(175,35)}.isdisjoint(walls),
            "invalid east landing or opened unguarded connection")
    data=game/"Data"
    outside=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    attrs=loads((data/"Tilesets.rxdata").read_bytes())[outside].attrs
    name=attrs["@tileset_name"].decode("ascii")
    sea=attrs["@autotile_names"][1].decode("ascii")
    require(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",name) and
            re.fullmatch(r"(?:[A-Za-z0-9]+_)*Sea without shore",sea),
            "staged Kanto Outside metadata changed")
    for attr,digest in beach.PALETTE_HASHES.items():
        actual=sha(game/"Graphics/Tilesets"/(name+".png")) if attr=="art" else sha256(attrs[attr].data).hexdigest()
        require(actual==digest,"staged Kanto palette changed: "+attr)
    require(sha(game/"Graphics/Autotiles"/(sea+".png"))==beach.SEA_SHA,"wrong staged Kanto sea autotile")
    return beach.map_bytes(size,layers,outside)


def authentic_yard_and_route(game,donor):
    ref=ROOT/"alola-route-reference/qa/mapid_lab"
    def doc(name):
        return json.loads((ref/name).read_text(encoding="utf8"))
    audit(ref,donor)
    outside=doc("alola_outskirts_school_approach_layout.json")
    yard_doc=doc("alola_trainers_school_layout.json")
    layers,walls,seals=route_compose(doc("alola_route01_layout.json"),outside,yard_doc)
    yard,yard_walls=school.geometry(yard_doc)
    yw,yh=yard_doc["size"]
    require({(11,19),(11,18),(1,48),(1,52)}.isdisjoint(walls),"route landmarks collide")
    require({(17,17),(17,16),(18,16),(17,27),(17,11)}.isdisjoint(yard_walls),"yard landmarks collide")
    require(seals.pop((0,48))=="School west exit" and (0,52) in walls and (17,10) in yard_walls,
             "source gate or actual school door differs")
    for grid,blocks,width,(x,y) in ((layers,walls,ROUTE_W,(0,48)),(yard,yard_walls,yw,(17,28))):
        idx=x+y*width
        require((x,y) in blocks and grid[1][idx]==main_route.TREE and not grid[2][idx],
                "schoolyard connection is not a reviewed border tile")
        grid[0][idx],grid[1][idx]=main_route.D,0
        blocks.remove((x,y))
    data=game/"Data"
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    tilesets=loads((data/"Tilesets.rxdata").read_bytes())
    sheet=tilesets[slot]
    art=sheet.attrs["@tileset_name"].decode("ascii")
    route_collision(sheet,(game/"Graphics/Tilesets"/(art+".png")).read_bytes(),
                    layers,walls,outside["center_facade"])
    school.audit_palette(game,tilesets,slot,yard_doc,yard,yard_walls)
    require(set(seals)<=walls and (0,52) in walls and (17,10) in yard_walls,
             "an unrelated access changed")
    floor={(x,y) for y in range(ROUTE_H) for x in range(ROUTE_W)}-walls
    yard_floor={(x,y) for y in range(yh) for x in range(yw)}-yard_walls
    def steps(key,seq,limit):
        require(seq and len(seq)<=limit,"unexpected native itinerary length: "+key)
        (data/f"alola-hauoli-{key}-walk.txt").write_text(
            "".join(",".join(map(str,row))+"\n" for row in seq),encoding="ascii")
    steps("route-gate",path((1,48),(1,52),floor),20)
    steps("yard-door",path((17,17),(17,11),yard_floor),30)
    steps("yard-exit",path((17,11),(17,27),yard_floor),40)
    return {6010:map_bytes({"size":[ROUTE_W,ROUTE_H]},layers,slot),
            6030:map_bytes(yard_doc,yard,slot)}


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
    require(legacy.parent==ROOT,"bad checkout")
    game=runner/"blue-alola-schoolyard-hauoli-runtime"
    profile=runner/"blue-alola-schoolyard-hauoli-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    donor=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(donor.is_relative_to(legacy),"not the pinned reference checked out for this job")
    receipt=runner/"blue-alola-schoolyard-hauoli.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==STOCK_COUNT,"Decades/Kanto baseline mismatch")
    start=loads((original_data/"System.rxdata").read_bytes()).attrs["@start_map_id"]
    start_map=loads((original_data/f"Map{start:03}.rxdata").read_bytes())
    slot=start_map.attrs["@tileset_id"] # valid metadata pointer only; no tiles from it are placed
    require(type(start) is int and start in loads((original_data/"MapInfos.rxdata").read_bytes()),
            "Decades start map is not indexed")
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
    blank_probe_sprite(game/"Graphics/Characters/AlolaNeutralQASprite.png")
    for name in ("alola_starter_native.rb","alola_starter_logic_native.rb","alola_starter_delivery.rb",
                 "alola_starter_transaction.rb","alola_starter_event.rb","alola_school_progress.rb","alola_school_exit.rb"):
        shutil.copy2(Path(__file__).with_name(name),data/name)
    def once(source, needle, replacement):
        require(source.count(needle)==1, "pinned school scaler anchor changed")
        return source.replace(needle, replacement, 1)
    for layer,file in (("campaign","Campaign.rb"),("story","Story.rb")):
        path = Path("Plugins/ZZZZ Blue Story and Presentation")/file
        src = (original/path).read_bytes().replace(b"\r\n", b"\n")
        local = game/path
        require(local.read_bytes().replace(b"\r\n", b"\n")==src,"stock school scaler differs")
        first = b"  module Teams\n    def initialize(*args)\n"
        hook = ("      fixed_alola_school=defined?(AlolaSchoolBattleProbe) && "
                "AlolaSchoolBattleProbe.keep_school_roster?(:"+layer+",self,args)\n").encode("ascii")
        src = once(src, first, first+hook)
        if layer=="campaign":
            src = once(src,b"      if BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n",
                       b"      if !fixed_alola_school && BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n")
            src = once(src,b"      BlueTrainerMoves.apply(self) if BlueCampaign.active? && trainerBattle?\n",
                       b"      BlueTrainerMoves.apply(self) if !fixed_alola_school && BlueCampaign.active? && trainerBattle?\n")
        else:
            src = once(src,b"        if @blue_story_cap\n",
                       b"        if @blue_story_cap && !fixed_alola_school\n")
        local.write_bytes(src)
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_ALOLA_HOME6027_PROFILE=str(profile),BLUE_ALOLA_HOME6027_NONCE=nonce,
               BLUE_ALOLA_STOCK_MAP=str(start),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    boot(game,profile,"baseline",f"{nonce},{BASE},{start}",env,2)
    stock=snap(data)
    infos=data/"MapInfos.rxdata"
    old=loads(infos.read_bytes())
    original_palette=sha(data/"Tilesets.rxdata")
    require(set(stock)==set(original_hash),"Kanto and Decades inventory changed in the scratch boot")
    require(len(old)==STOCK_COUNT,f"unexpected stock map index count: {len(old)}")
    clashes={6000,6001,6010,6027,6028,6029,6030,6031}&set(old)
    require(not clashes,f"an existing owner would be replaced: {sorted(clashes)}")
    ledger=read_json(LAB/"alola_lab_candidate.json")
    refs={row["id"]:row for row in ledger["maps"]}
    school=read_json(LAB/"alola_trainers_school_layout.json")
    require(refs[6030]["key"]=="alola:usum:trainers_school" and refs[6030]["state"]=="reference_only"
            and school["reference_id"]==6030 and school["size"]==[36,29] and school["enabled_events"]==0
            and all(not p["enabled"] for p in school["ports"].values()), "school exterior identity or seal changed")
    require(refs[6001]["key"]=="alola:usum:hauoli_city" and refs[6001]["state"]=="reference_only",
            "neutral target cannot overwrite a different Hauoli owner")
    payloads={6001:authentic_hauoli(game,donor),6027:blank_map([22,16],slot),
              **authentic_yard_and_route(game,donor)}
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
    for species in ("ROWLET",):
        phase=f"school_{species.lower()}"
        case=profile/phase
        for d in ("appdata","local","home","saves"):
            (case/d).mkdir(parents=True)
        local=dict(env,APPDATA=str(case/"appdata"),LOCALAPPDATA=str(case/"local"),
                   USERPROFILE=str(case/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(case),
                   BLUE_ALOLA_SCHOOL_STARTER=species)
        boot(game,case,phase,f"{nonce},{CASE},{species},5,5,4,3,2,2,2,1",local,1)
        require(not any((case/"saves").iterdir()),"school native case wrote a save")
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or baseline saves changed unexpectedly")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"native_battles":5,"native_great_balls_added":5,"gift_controls":2,"native_story_actions":4,"story_denials":3,"steps_through_opening":2,"scratch_town_gate_ready":True,"composed_hauoli_mounted":True,"first_city_steps":1,"early_gate_denials":2,"native_warps":2,"native_schoolyard_exit":1,
        "old_maps":len(stock),"preserved":True,"saves":0,"school_reference":6030,"starter_cases":["ROWLET"],
        "composed_city_terrain_tested":True,"schoolyard_terrain_tested":True,"school_interior_tested":False,"composed_route_terrain_tested":True,"school_reseats":"QA only","campaign_doors_opened":False,"scratch_reward_granted":True,"installed":False},
        sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
