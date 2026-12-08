"""Prove a scoped R02/Verdant reciprocal door on two authenticated QA terrains."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil

from alola_home_native import boot, inject, path, require, sha, snap
from alola_verdant_walk_native import cavern_and_steps
import sys
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01AY_NATIVE_ROUTE02_VERDANT_ROUNDTRIP_OK"
BASE="ALOLA_AL01AY_STOCK_BASELINE_OK"
ROUTE2_SHA="ac8dc3558d437c2641c42d00156846b7049a60d8507a6c0b94c854609f613222"


def route_and_steps(game,source):
    ref=(ROOT/"alola-route02-verdant-reference/qa/mapid_lab").resolve(strict=True)
    sys.path.insert(0,str(ref))
    import alola_route02_verdant_closed as closed
    # Do not import the Verdant composer until its own historic archive can
    # resolve dependencies; the Route 2 replay uses the older pinned gallery.
    route=closed.route
    proof=closed.receipt(source)
    require(proof["sha256"]==ROUTE2_SHA and proof["closed_face"]==(36,2) and
            proof["standing"]==(36,3) and proof["route_3_cap_unchanged"],
            "Route 2 source no longer matches its sealed thresholds")
    doc,_,_,layers,walls,_=closed.edit()
    require(doc["size"]==[40,36] and closed.ENDS[6011]["approach"]==[22,1] and
            closed.ENDS[6011]["boundary"]==[22,0],"Route 3 boundary identity changed")
    data=game/"Data"
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    route.audit_palette(game,loads((data/"Tilesets.rxdata").read_bytes()),slot,doc,layers,walls)
    blob=route.map_bytes(doc,layers,slot)
    dry={(x,y) for y in range(36) for x in range(40)}-walls
    lip=(36,3)
    start=tuple(doc["anchors"]["hauoli_approach"])
    checkpoint=(22,1)
    rows=path(start,checkpoint,dry)+[(0,8,*checkpoint)]+path(checkpoint,lip,dry)+[(0,8,*lip)]
    rows.extend(path(lip,start,dry))
    return blob,rows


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
    game=runner/"blue-alola-route02-verdant-runtime"
    profile=runner/"blue-alola-route02-verdant-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-route02-verdant-native.json"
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
    # Verdant. Inventory must remain identical, then bytes must stay fixed.
    require(set(stock)==set(original_hash),"stock boot changed the map inventory")
    require(len(old)==385 and not ({6011,6012,6032}&set(old)),
            "stock MapInfos changed inventory size or claimed an Alola ID")
    boot_changed=sorted(name for name in stock if stock[name]!=original_hash[name])
    print("ALOLA_AL01AY_STOCK_BOOT_MAP_REWRITES",json.dumps(boot_changed))
    require(276 in old and not ({6011,6012,6032}&set(old)),
            "existing IDs would be overwritten or an external exit was found")
    route,rows=route_and_steps(game,source)
    cave,cave_anchors,cave_legs=cavern_and_steps(game,source,segmented=True)
    require(cave_anchors[0]==(22,56) and cave_anchors[1]==(22,53) and len(cave_legs[0])==3,
            "Verdant entrance landmark changed")
    walked=sum(r[0] for r in rows)
    require(len(rows)-walked==2,"expected two closed Route 2 approaches before reciprocal door")
    (data/"alola-route02-verdant.txt").write_text(
        "".join(",".join(map(str,row))+"\n" for row in rows),encoding="ascii")
    index=dict(old)
    issued={}
    for offset,(mid,blob) in enumerate(((6011,route),(6032,cave)),1):
        result=data/f"Map{mid:03}.rxdata"
        with result.open("xb") as out:
            out.write(blob)
        issued[result.name.casefold()]=sha(result)
        index[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {mid}".encode("ascii"),
            "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+offset,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    require(loads(infos.read_bytes())==index,"baseline MapInfos changed")
    boot(game,profile,"route02_verdant",f"{nonce},{CASE},6011,6032,{walked},6,3,2,0",env,1)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"map_ids":[6011,6032],"native_route_steps":walked,
        "native_cave_steps":6,"sealed_route_3":True,"blocked_probes":3,"trial_events":0,"old_maps":len(stock),
        "save_files":0,"native_warps":2,"baseline_preserved_after_mount":True,"installed":False},
        sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
