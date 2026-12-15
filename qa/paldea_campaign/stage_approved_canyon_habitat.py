"""Stage a surveyed northern Canyon rocky-floor habitat without opening travel."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from mount_approved_blueberry import SITES
from mount_approved_cabo_poco_path import ROOT, loads, pack, serialize, table
from mount_approved_gym_towns import crop, reviewed
from paldea_open_world_encounters import assemble_map
from stage_approved_opening_art import child, require
from stage_approved_savanna_habitat import decode, EDITIONS, DAYPARTS

MID=8084
MAP="Data/Map8084.rxdata"
TILES="Data/Tilesets.rxdata"
ART="Graphics/Tilesets/PaldeaApprovedGeometry8084.png"
PLAN="Data/blue-paldea-habitat/Canyon8084.json"
RUNTIME="Data/blue-paldea-habitat/Runtime.rb"
PROOF="blueberry-canyon-habitat-source.json"
PIN_WALK_SAVANNA="0180d6ff6979336c2ced7d5cdcdc15640a2393e72d835d6dd90168f563e7b083"
PIN_NATIVE_COASTAL="d03fcc847ede53388d3c53e792d7874b948157daecff047857a2c1544d6f5e15"
PIN_TILES="c6322fa6df6a821f0c4d2204fabf0f88c8838b8a248f783503f952aae7652ab9"
PIN_ART="a4045feb08b13de6d85b87bb3848e96d330c6356e9f8fa8e37dfadd2542fa5da"
PIN_SAVANNA_BAKED="ebf9145d7808e781b9ba4d54364c8874f463e11840ab7a22f97b221c8e7cf777"
REFERENCE="https://bulbapedia.bulbagarden.net/wiki/Canyon_Biome#Pok%C3%A9mon"
ROWS=((40,"GEODUDE_1",59,70),(15,"GRAVELER_1",59,70),(40,"TYROGUE",59,70),
      (20,"DEERLING_2",59,70),(9,"SAWSBUCK_2",59,70))
ACTIVE={(x,y) for y in range(5,10) for x in range(35,44)}
WALK_ANCHORS={(33,6),(44,10)}

def digest(raw):
    return sha256(raw).hexdigest()

def stage(base,archive,contract,savanna,out):
    base,archive,contract,savanna=(p.resolve(strict=True) for p in (base,archive,contract,savanna))
    require(not out.exists() and not any(out.resolve().is_relative_to(p) for p in (base,archive,contract,savanna)),
            "Isolated new QA destination required")
    site,=(row for row in SITES if row[0]==MID)
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in owners.items() if v["id"]==MID]==["paldea:sv:canyon_biome"],
            "Unexpected Canyon MapID ownership")
    art,meta=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],site[3])
    raw=child(base,MAP).read_bytes()
    tile_art=child(base,ART).read_bytes()
    t_in=child(base,TILES).read_bytes()
    require(digest(t_in)==PIN_TILES and meta["sha256"]==PIN_ART and tuple(meta["tiles"])==(63,63) and
            digest(child(base,"Data/Map8082.rxdata").read_bytes())==PIN_WALK_SAVANNA and
            digest(child(base,"Data/Map8083.rxdata").read_bytes())==PIN_NATIVE_COASTAL and
            digest(child(savanna,"Data/Map8082.rxdata").read_bytes())==PIN_SAVANNA_BAKED,
            "Signed track or sibling geometry preimage changed")
    obj,(w,h),before=read_cells(raw)
    slot=obj.attrs["@tileset_id"]
    floor=reviewed(art,site[4])
    exact={ (x,y) for y in range(h) for x in range(w) if before[y*w+x]==385 }
    require((w,h)==(63,63) and len(exact)==79 and exact==floor and ACTIVE<=exact and len(ACTIVE)==45 and
            not ACTIVE&WALK_ANCHORS and not obj.attrs["@events"] and not obj.attrs["@encounter_list"] and
            not any(before[w*h:]) and raw==pack({"width":w,"height":h},slot,[before[:w*h],[0]*(w*h),[0]*(w*h)]),
            "Canyon ground is not the signed dry upper plateau, or has new events")
    reserved=exact-ACTIVE
    require(WALK_ANCHORS<=reserved and len(reserved)==34 and
            all(min(abs(x-u)+abs(y-v) for u,v in WALK_ANCHORS)>=2 for x,y in ACTIVE),
            "Canyon route frontages unintentionally became habitat")
    common=loads(t_in)
    baked=deepcopy(common)
    already_savanna=loads(child(savanna,TILES).read_bytes())
    savanna_obj,_,_=read_cells(child(savanna,"Data/Map8082.rxdata").read_bytes())
    savanna_slot=savanna_obj.attrs["@tileset_id"]
    require(slot!=savanna_slot and len(common)==len(already_savanna) and
            [i for i,(a,b) in enumerate(zip(common,already_savanna)) if a!=b]==[savanna_slot],
            "Savanna is not independently rebaseable")
    label=b"PaldeaApprovedGeometry8084"
    tile=baked[slot]
    require(tile.attrs["@id"]==slot and tile.attrs["@tileset_name"]==label and
            [i for i,tile in enumerate(common) if tile and tile.attrs["@tileset_name"]==label]==[slot],
            "Canyon geometry tileset is not exclusive")
    keys=("@passages","@priorities","@terrain_tags")
    p,q,t=(decode(tile.attrs[key]) for key in keys)
    tag=241
    require(len(p)==len(q)==len(t)==386 and
            all(not row or tag not in decode(row.attrs["@terrain_tags"]) for row in common),
            "Canyon palette and shared terrain ID conflict")
    p.append(0)
    q.append(0)
    t.append(tag)
    for key,value in zip(keys,(p,q,t)):
        tile.attrs[key]=table(value)
    mask=["".join("W" if (x,y) in ACTIVE else "." for x in range(w)) for y in range(h)]
    result,selected=assemble_map(raw,map_id=MID,expected_sha256=digest(raw),mask=mask,reserved=reserved,
        dry_floor=385,wilderness=386,passages=p,priorities=q,terrain_tags=t,land_tag=tag,tileset_png=tile_art)
    observed,_,after=read_cells(result)
    require(set(selected)==ACTIVE and all(after[i]==before[i] for i in range(len(after))
                                          if (i%w,i//w) not in ACTIVE) and
            all(value==observed.attrs[k] for k,value in obj.attrs.items() if k!="@data"),
            "Canyon changed collision, unsupported floor or map events")
    require(len(baked)==len(common) and [i for i,(a,b) in enumerate(zip(common,baked)) if a!=b]==[slot],
            "Canyon accidentally changed the shared table length or unrelated slot")
    tiles_bytes=serialize(baked)
    require(loads(tiles_bytes)==baked,"Canyon tile record did not round-trip")
    combined=deepcopy(already_savanna)
    combined[slot]=tile
    require(len(combined)==len(common) and
            [i for i,(a,b) in enumerate(zip(already_savanna,combined)) if a!=b]==[slot] and
            combined[savanna_slot]==already_savanna[savanna_slot] and
            loads(serialize(combined))==combined,
            "Isolated Canyon slot cannot compose without disturbing Savanna or other regions")
    version_table={edition:{period:ROWS for period in DAYPARTS} for edition in EDITIONS}
    native={"format":1,"maps":[{"map_id":MID,"shape":[w,h],"map_sha256":digest(result),
        "reserved":sorted(reserved),"habitats":[{"method":"land","step_chance":17,
                                                 "cells":selected,"pools":version_table}]}]}
    shipped={MAP:result,TILES:tiles_bytes,PLAN:(json.dumps(native,indent=2)+"\n").encode(),
             RUNTIME:child(contract,"paldea_habitat_runtime.rb").read_bytes(),
             "preimage/Data/Map8084.rxdata":raw,"preimage/Graphics/Tilesets/PaldeaApprovedGeometry8084.png":tile_art}
    receipt={"format":1,"status":"qa_delta_only","map_id":MID,"signed_art_sha256":PIN_ART,
             "preimage":{MAP:digest(raw),TILES:PIN_TILES,ART:digest(tile_art)},
             "shared_terrain":tag,"tile":386,"slot":slot,"unchanged_tileset_record_count":len(common),
             "compose_smoke":{"sibling_savanna_slot":savanna_slot,"verified_isolated":True},
             "dry_native_plateau":len(exact),"eligible_points":len(selected),"reserved_native":sorted(reserved),
             "source":REFERENCE,"selection":"ordinary shared northern rocky area subset; both editions and all four periods",
             "species":[row[1] for row in ROWS],"whole_biome_roster":False,"water":False,"caves":False,
             "bridges":False,"stairs":False,"warps":False,"trial":False,"boot":False,"gameplay":False,
             "files":{name:digest(blob) for name,blob in shipped.items()}}
    shipped[PROOF]=(json.dumps(receipt,indent=2)+"\n").encode()
    for rel,source in shipped.items():
        path=out/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(source)
    print("PALDEA_BB_CANYON_WALK_ENCOUNTERS_STATIC_OK",MID,len(exact),len(selected),len(reserved),
          len(ROWS),len(common),"same_terrain_unchanged_other_slots")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","contract","savanna","out"): cli.add_argument("--"+key,type=Path,required=True)
    p=cli.parse_args()
    stage(p.base,p.archive,p.contract,p.savanna,p.out)
