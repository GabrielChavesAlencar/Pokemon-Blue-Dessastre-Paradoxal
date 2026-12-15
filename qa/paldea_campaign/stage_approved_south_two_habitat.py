"""Add one physically signed prairie branch off the existing Area Two road."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import struct

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT, loads, serialize, table
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_open_world_encounters import assemble_map
from stage_approved_asado_habitat import entrances, neighbors, sha, trail, terrain, TAG, EDI, PERIOD
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child, require

MID=8013
MAP=f"Data/Map{MID}.rxdata"
TILES="Data/Tilesets.rxdata"
PNG="Graphics/Tilesets/PaldeaApprovedGeometry8013.png"
PLAN="Data/blue-paldea-habitat/SouthTwo8013.json"
RUNTIME="Data/blue-paldea-habitat/Runtime.rb"
PROOF="south-two-prairie-habitat-source.json"
ART="exteriores/14-paldea-south-area-2/mapa.png"
PIN_ART="bd0a1899c24a1ca88e18b41d65b6203a35d45cc8c8c1bf56a61c48b3f0031dbd"
SOURCE=("https://bulbapedia.bulbagarden.net/wiki/South_Province_(Area_Two)#Pok%C3%A9mon",
        "https://pokeidb.com/location/south-province-area-two",
        "https://rotomlabs.net/locations/scarlet-violet/south-province/area-two")
PRAIRIE=((60,"MAREEP",9,14),(60,"HOPPIP",7,8),(1,"HAPPINY",7,14),
         (60,"FLETCHLING",7,14),(30,"MASCHIFF",10,14))
STARLY=(20,"STARLY",7,14)
WEST_GATE=(5,13)
EAST_GATE=(64,30)

def grassland(rgb):
    r,g,b=rgb
    return ((160<=r<=183 and r-g==g-b==38) or (186<=r<=203 and (r-g,g-b)==(31,47)) or
            (143<=r<=157 and (g-r,g-b)==(16,76)) or (128<=r<=140 and (g-r,g-b)==(38,85)))

def ground_pixel(rgb):
    return grassland(rgb) or rgb==(198,171,114)

def walkable(cells,w,h):
    return {(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}

def run(base,archive,impl,asado,out):
    base,archive,impl,asado=(p.resolve(strict=True) for p in (base,archive,impl,asado))
    require(not out.exists() and not any(out.resolve().is_relative_to(p) for p in (base,archive,impl,asado)),
            "Use a fresh segregated QA patch")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([name for name,row in registry.items() if row["id"]==MID]==["paldea:sv:province_02"],
            "South2 MapID ownership changed")
    art,meta=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],ART)
    art=art.convert("RGB")
    require(tuple(meta["tiles"])==(69,52) and meta["sha256"]==PIN_ART,"Signed Map8013 art changed")
    bytes0=child(base,MAP).read_bytes()
    image=child(base,PNG).read_bytes()
    tiles0=child(base,TILES).read_bytes()
    cortondo=child(base,"Data/Map8003.rxdata").read_bytes()
    gym=child(base,"cortondo-trial-receipt.json").read_bytes()
    town_,_,_=read_cells(cortondo)
    require(len(town_.attrs["@events"])>=10 and json.loads(gym)["mapid"]==8003,
            "Real Cortondo/Olive Roll stage needs the exact native map, not a placeholder")
    road=json.loads(child(base,"cortondo-approach-receipt.json").read_bytes())["roads"]
    require(tuple(road["cortondo"]["approach"])==WEST_GATE and
            tuple(road["cortondo_return"]["arrival"])==WEST_GATE,"Cortondo gate anchor changed")
    raw,(w,h),prior_cells=read_cells(bytes0)
    require((w,h)==(69,52) and not raw.attrs["@encounter_list"],"Unexpected southern native layout")
    events=raw.attrs["@events"]
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    require({(4,13),(65,30)}<=occupied,"Both guarded province actions must still exist")
    all_arrivals=entrances(base,w,h,mid=MID)
    arrivals={(x,y) for mid,_eid,x,y in all_arrivals}
    require({WEST_GATE,EAST_GATE}<=arrivals,"Both authenticated reciprocal arrivals required")
    old_ground=walkable(prior_cells,w,h)
    earlier_route=trail(old_ground-occupied,WEST_GATE,EAST_GATE)
    safe=occupied|arrivals|{WEST_GATE,EAST_GATE}
    no_wild_zone={(x,y) for y in range(h) for x in range(w)
                  if min(abs(x-a)+abs(y-b) for a,b in safe)<=2 or
                  (18<=x<=32 and 24<=y<=31) or (44<=x<=48 and 27<=y<=32) or
                  (47<=x<=53 and 33<=y<=38)}
    # Visual shorthands from the exact 32-pixel cells; these color families are
    # ordinary flat dry prairie, not the orchard props, cliff face, or river.
    field={(x,y) for y in range(37,42) for x in range(34,43)
           if sum(grassland(v) for v in samples(art,(x,y)))>=35}
    require(len(field)==37 and not field&no_wild_zone and connected(field,(40,37))==field,
            f"Approved prairie geometry changed: {len(field)} signed, {len(field&no_wild_zone)} protected, "
            f"{len(connected(field,(40,37)))} connected")
    approaches={(x,y) for y in range(34,38) for x in range(38,45)
                if sum(ground_pixel(v) for v in samples(art,(x,y)))>=29}
    road_set=set(earlier_route)
    target=(40,37)
    # A short visible connector from an existing dry shoulder. All connector
    # tiles remain neutral; a side branch is never a new through route.
    tails=[]
    for point in sorted(old_ground&approaches):
        traversable=(approaches-old_ground-occupied)|{point}
        if target not in connected(traversable,point): continue
        lane=trail(traversable,point,target)
        if all(abs(point[0]-x)+abs(point[1]-y)>=3 for x,y in safe):
            tails.append((len(lane),point,lane))
    require(tails,f"No native shoulder joins field; candidate shoulder {sorted(approaches&old_ground)}")
    _,entry,link=min(tails)
    added=(field|set(link))-old_ground
    require(len(link)<=7 and len(added)>=22 and not added&no_wild_zone,
            f"Shoulder evidence outside bound: {len(link)} link cells, {len(added)} new, {sorted(added&no_wild_zone)} protected")
    touch={p for p in old_ground if any(q in added for q in neighbors(p))}
    require(len(touch)<=6 and touch<=connected(old_ground-occupied,entry) and
            all(max(abs(x-entry[0]),abs(y-entry[1]))<=3 for x,y in touch),
            f"The short field branch would open a second way to cross an authored route: {sorted(touch)}")
    active=field-set(link)-road_set-no_wild_zone
    require(len(active)>=27 and not active&road_set,"Route or neutral connector became habitat")

    # Leave native road collision/ownership untouched, then mark only the field.
    scratch=list(prior_cells)
    for x,y in added:
        i=y*w+x
        require(scratch[i]==384 and scratch[i+w*h]==scratch[i+2*w*h]==0,"Field would overwrite a native layer")
        scratch[i]=385
    from build_johto_events import EVENT_CLASSES
    from paldea_cabo_poco import RubyData
    raw.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(scratch))+
                                         struct.pack(f"<{len(scratch)}H",*scratch))
    field_base=serialize(raw,EVENT_CLASSES)
    observed,_,observed_cells=read_cells(field_base)
    require(observed==raw and observed_cells==scratch and
            {i for i,(a,b) in enumerate(zip(prior_cells,scratch)) if a!=b}=={y*w+x for x,y in added},
            "Local dry-prairie mount changed more than its signed shape")
    old_tiles=loads(tiles0)
    own_tiles=deepcopy(old_tiles)
    slot=raw.attrs["@tileset_id"]
    tile=own_tiles[slot]
    require(tile.attrs["@id"]==slot and tile.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8013" and
            all(not row or TAG not in terrain(row.attrs["@terrain_tags"]) for row in old_tiles),
            "Unexpected South2 or shared tag ownership")
    keys=("@passages","@priorities","@terrain_tags")
    p,q,t=(terrain(tile.attrs[k]) for k in keys)
    require(len(p)==len(q)==len(t)==386,"Unexpected South2 palette")
    for key,value in zip(keys,(p+[0],q+[0],t+[TAG])):
        tile.attrs[key]=table(value)
    reserved=no_wild_zone|road_set|set(link)
    require(not reserved&active,"Safe town/gates overlap eligible prairie")
    mask=["".join("W" if (x,y) in active else "." for x in range(w)) for y in range(h)]
    result,chosen=assemble_map(field_base,map_id=MID,expected_sha256=sha(field_base),mask=mask,reserved=reserved,
        dry_floor=385,wilderness=386,passages=p+[0],priorities=q+[0],terrain_tags=t+[TAG],
        land_tag=TAG,tileset_png=image)
    final,dims,cells=read_cells(result)
    require(dims==(w,h) and set(chosen)==active and
            all(final.attrs[k]==v for k,v in raw.attrs.items() if k!="@data") and
            {i for i,(a,b) in enumerate(zip(scratch,cells)) if a!=b}=={y*w+x for x,y in active},
            "Southeastern habitat changed a signed gate or unrelated layer")
    require(len(old_tiles)==len(own_tiles) and [i for i,(a,b) in enumerate(zip(old_tiles,own_tiles)) if a!=b]==[slot],
            "South2 changed an unrelated global table")

    asado_receipt=json.loads(child(asado,"asado-sand-habitat-source.json").read_bytes())
    asado_tiles=loads(child(asado,TILES).read_bytes())
    a_slot=asado_receipt["slot"]
    require(a_slot!=slot and len(asado_tiles)==len(old_tiles) and asado_receipt["base"][TILES]==sha(tiles0)
            and [i for i,(a,b) in enumerate(zip(asado_tiles,old_tiles)) if a!=b]==[a_slot],
            "Does not compose independently with Asado")
    joint=deepcopy(asado_tiles)
    joint[slot]=tile
    require(loads(serialize(joint))==joint and
            [i for i,(a,b) in enumerate(zip(joint,old_tiles)) if a!=b]==sorted((a_slot,slot)),
            "Combined unchanged-record proof failed")

    pools={ed:{time:PRAIRIE+((STARLY,) if time!="night" else ()) for time in PERIOD} for ed in EDI}
    runtime={"format":1,"maps":[{"map_id":MID,"shape":[w,h],"map_sha256":sha(result),
                 "reserved":sorted(reserved),"habitats":[{"method":"land","step_chance":15,"cells":chosen,"pools":pools}]}]}
    assets={MAP:result,TILES:serialize(own_tiles),PLAN:(json.dumps(runtime,indent=2)+"\n").encode(),
            RUNTIME:child(impl,"paldea_habitat_runtime.rb").read_bytes(),"preimage/"+MAP:bytes0,
            "preimage/"+TILES:tiles0,"preimage/"+PNG:image,"field-preimage/"+MAP:field_base}
    report={"status":"qa_delta_only","scope":"central southern dry prairie off the Cortondo–Mesagoza road",
            "map_id":MID,"tile":386,"terrain_tag":TAG,"source":SOURCE,"signed_art":PIN_ART,
            "preimage":{MAP:sha(bytes0),TILES:sha(tiles0),PNG:sha(image)},
            "new_walkable_cells":sorted(added),"certified_field_cells":len(field),
            "field_overlay_map_sha256":sha(field_base),"neutral_link":link,"active_cells":chosen,
            "protected_road_length":len(earlier_route),"actual_gate_arrivals":all_arrivals,
            "Cortondo_map_unchanged_sha256":sha(cortondo),"Olive_Roll_scene_unchanged_sha256":sha(gym),
            "day_or_evening_species":len(PRAIRIE)+1,"night_species":len(PRAIRIE),
            "asado_compose_distinct_slot":a_slot,"new_outbound_transfers":0,
            "town_wild":False,"olive_trial_wild":False,"water_wild":False,"boot":False,"gameplay":False,
            "files":{name:sha(body) for name,body in assets.items()}}
    assets[PROOF]=(json.dumps(report,indent=2)+"\n").encode()
    for name,body in assets.items():
        path=out/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(body)
    print("PALDEA_SOUTH_TWO_PRAIRIE_WALK_STATIC_OK",MID,len(field),len(chosen),len(added),len(link),
          len(earlier_route),len(all_arrivals),"cortondo_gym_routes_asado_unchanged")
if __name__=="__main__":
    c=argparse.ArgumentParser(description=__doc__)
    for p in ("base","archive","impl","asado","out"):c.add_argument("--"+p,type=Path,required=True)
    a=c.parse_args()
    run(a.base,a.archive,a.impl,a.asado,a.out)
