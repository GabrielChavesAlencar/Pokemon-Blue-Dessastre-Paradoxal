"""Montar um pasto seco assinado da Província Leste 1, sem abrir ligações."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import struct

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from mount_approved_cabo_poco_path import ROOT, loads, serialize, table
from mount_approved_east_north_provinces import SITES
from mount_approved_gym_towns import crop, reviewed
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData
from paldea_open_world_encounters import assemble_map
from stage_approved_asado_habitat import EDI, PERIOD, TAG, entrances, neighbors, sha, terrain
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child, require

MID=8021
MAP="Data/Map8021.rxdata"
TILES="Data/Tilesets.rxdata"
PNG="Graphics/Tilesets/PaldeaApprovedGeometry8021.png"
RUNTIME="Data/blue-paldea-habitat/Runtime.rb"
PLAN="Data/blue-paldea-habitat/EastOne8021.json"
REPORT="east-one-prairie-habitat-source.json"
ART="exteriores/19-paldea-east-area-1/mapa.png"
ART_SHA="4dde7ff2a56e29b134967ea74add58f90a94d6eda1d6810b176f21d86c5f43b9"
SOURCE=("https://bulbapedia.bulbagarden.net/wiki/East_Province_(Area_One)#Pok%C3%A9mon",
        "https://pokeidb.com/location/east-province-area-one",
        "https://rotomlabs.net/locations/scarlet-violet/east-province/area-one")
NATIVE_ENDS={(26,8),(30,19)}
EXACT_LANE=((30,16),(29,16),(28,16))
ORDINARY=((40,"SKIPLOOM",18,23),(2,"DUNSPARCE",17,23),(70,"DEERLING_1",17,23),
          (60,"LITLEO",18,23),(10,"STEENEE",21,23),(30,"ROOKIDEE",17,23),
          (20,"CORVISQUIRE",18,23),(80,"LECHONK",17,18),(10,"PAWMO",18,23),
          (2,"TOEDSCOOL",18,23))
VIOLET=(20,"GULPIN",17,17)
DARK=(40,"MURKROW",17,23)

def grass(px):
    r,g,b=px
    return 126<=r<=154 and (g-r,g-b) in {(38,85),(16,76)}

def stage(base,archive,impl,asado,south,out):
    dirs=[p.resolve(strict=True) for p in (base,archive,impl,asado,south)]
    base,archive,impl,asado,south=dirs
    require(not out.exists() and not any(out.resolve().is_relative_to(p) for p in dirs),"Use fresh QA stage")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    art,meta=crop(archive,index,ART)
    art=art.convert("RGB")
    require(meta["sha256"]==ART_SHA and tuple(meta["tiles"])==(96,52),"Wrong signed East Area One raster")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([n for n,t in owners.items() if t["id"]==MID]==["paldea:sv:province_10"],"Unexpected MapID")
    seed,=(s for s in SITES if s[0]==MID)
    signed_road=reviewed(art,seed[4])
    edited_sources={
        key:sha(child(base,key).read_bytes()) for key in (
        "Data/Map8004.rxdata","Data/Map8005.rxdata","Data/Map8022.rxdata","Data/Map8023.rxdata",
        "paldea-opening-starter.rb","artazon-road-receipt.json","levincia-iono-receipt.json",
        "legends-trail-story-receipt.json")}
    pre=child(base,MAP).read_bytes()
    m,(w,h),before=read_cells(pre)
    old={(i%w,i//w) for i,v in enumerate(before[:w*h]) if v==385}
    require((w,h)==(96,52) and not m.attrs["@events"] and not m.attrs["@encounter_list"] and
            old==signed_road and len(old)==16 and NATIVE_ENDS<=old and not any(before[w*h:]),
            "Existing East Area One walk, events or collision changed")
    require(not entrances(base,w,h,mid=MID),
            "There is a newly armed native arrival: a fresh protected-stance review is required")

    # Explicit small northwestern shoulder west of the road, not the center,
    # gate, tower, elevated rocks, river or seaside cohort. No grass rustle is required.
    candidate={(x,y) for y in range(15,21) for x in range(26,29)
               if sum(grass(c) for c in samples(art,(x,y)))>=35}
    require(len(candidate)==11,"Signed local meadow must have exactly eleven candidates")
    edge_clearance={(x,y) for x in range(w) for y in range(h)
                    if min(abs(x-a)+abs(y-b) for a,b in NATIVE_ENDS)<=2}
    meadow=candidate-edge_clearance
    neutral=set(EXACT_LANE)
    require(len(meadow)==10 and connected(meadow,EXACT_LANE[-1])==meadow and
            neutral&old=={EXACT_LANE[0]} and EXACT_LANE[-1] in meadow and
            all(0<x<40 and 9<y<22 and sum(grass(c) for c in samples(art,(x,y)))>=35
                for x,y in (meadow|neutral)-old),
            "Existing road and meadow no longer share a short signed dry branch")
    new=(meadow|neutral)-old
    touched={p for p in old if set(neighbors(p))&new}
    require(touched=={EXACT_LANE[0]} and len(new)==11 and not new&edge_clearance,
            "The meadow branch touches an additional road shoulder or gate area")
    active=meadow-neutral
    protected=edge_clearance|old|neutral
    require(len(active)==9 and not active&protected,"East One wildlife overlapped a neutral point")
    cells=list(before)
    for x,y in new:
        i=y*w+x
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Native event or tile would be overwritten")
        cells[i]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                                     struct.pack(f"<{len(cells)}H",*cells))
    field=serialize(m,EVENT_CLASSES)
    after,shape,field_planes=read_cells(field)
    require(after==m and shape==(w,h) and len(connected(old|new,(26,8)))==len(old|new) and
            {i for i,(a,b) in enumerate(zip(before,field_planes)) if a!=b}=={y*w+x for x,y in new},
            "A collision layer or bypass was inserted outside the certified meadow")

    t0=child(base,TILES).read_bytes()
    tile_art=child(base,PNG).read_bytes()
    t_before=loads(t0)
    updated=deepcopy(t_before)
    slot=m.attrs["@tileset_id"]
    own=updated[slot]
    require(own.attrs["@id"]==slot and own.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8021" and
            all(not row or TAG not in terrain(row.attrs["@terrain_tags"]) for row in t_before),
            "Unexpected shared Tilesets baseline")
    keys=("@passages","@priorities","@terrain_tags")
    p,q,t=(terrain(own.attrs[k]) for k in keys)
    require(len(p)==len(q)==len(t)==386,"Unexpected East One terrain table")
    for key,vals in zip(keys,(p+[0],q+[0],t+[TAG])):
        own.attrs[key]=table(vals)
    mask=["".join("W" if (x,y) in active else "." for x in range(w)) for y in range(h)]
    result,points=assemble_map(field,map_id=MID,expected_sha256=sha(field),mask=mask,reserved=protected,
        dry_floor=385,wilderness=386,passages=p+[0],priorities=q+[0],terrain_tags=t+[TAG],
        land_tag=TAG,tileset_png=tile_art)
    baked,dims,tiles=read_cells(result)
    require(dims==(w,h) and set(points)==active and
            all(baked.attrs[k]==v for k,v in after.attrs.items() if k!="@data") and
            {i for i,(a,b) in enumerate(zip(cells,tiles)) if a!=b}=={y*w+x for x,y in active},
            "An unrelated map layer, story or gate changed")
    edited_pal=serialize(updated)
    require(loads(edited_pal)==updated and len(updated)==len(t_before) and
            [i for i,(a,b) in enumerate(zip(t_before,updated)) if a!=b]==[slot],
            "East One palette edit changed another global record")

    plans=[]
    comp=deepcopy(t_before)
    sibling_slots=[]
    sibling_specs=((8034,asado,"asado-sand-habitat-source.json","Asado8034"),
                   (8013,south,"south-two-prairie-habitat-source.json","SouthTwo8013"))
    for mid,root,receipt,plan in sibling_specs:
        record=json.loads(child(root,receipt).read_bytes())
        exact=record.get("preimage",record.get("base"))
        native=loads(child(root,TILES).read_bytes())
        body=child(root,f"Data/Map{mid}.rxdata").read_bytes()
        map_body,_,_=read_cells(body)
        sibling=map_body.attrs["@tileset_id"]
        require(record.get("slot",sibling)==sibling,"Sibling receipt reports a conflicting slot")
        doc=json.loads(child(root,f"Data/blue-paldea-habitat/{plan}.json").read_bytes())
        other,=doc["maps"]
        require(exact[TILES]==sha(t0) and doc["format"]==1 and other["map_id"]==mid and
                other["map_sha256"]==sha(body) and
                sibling!=slot and sibling not in sibling_slots and len(native)==len(t_before) and
                [i for i,(a,b) in enumerate(zip(native,t_before)) if a!=b]==[sibling] and
                terrain(native[sibling].attrs["@terrain_tags"])[386]==TAG,
                "Sibling base habitat not compatible with the same untouched global table")
        comp[sibling]=native[sibling]
        sibling_slots.append(sibling)
        plans.append(other)
    comp[slot]=own
    require([i for i,(a,b) in enumerate(zip(comp,t_before)) if a!=b]==sorted([slot,*sibling_slots]) and
            loads(serialize(comp))==comp,"Three distinct native palette rows did not compose independently")
    variants={ed:{pd:ORDINARY+((VIOLET,) if ed=="violet" else ())+
                            ((DARK,) if pd in ("evening","night") else ()) for pd in PERIOD} for ed in EDI}
    local={"map_id":MID,"shape":[w,h],"map_sha256":sha(result),"reserved":sorted(protected),
           "habitats":[{"method":"land","step_chance":15,"cells":points,"pools":variants}]}
    rut=child(impl,"paldea_habitat_runtime.rb").read_bytes()
    assets={MAP:result,TILES:edited_pal,PLAN:(json.dumps({"format":1,"maps":[local]},indent=2)+"\n").encode(),
            RUNTIME:rut,"preimage/"+MAP:pre,"preimage/"+TILES:t0,"preimage/"+PNG:tile_art,"field-preimage/"+MAP:field}
    report={"status":"qa_delta_only","map_id":MID,"slot":slot,"shared_tag":TAG,"wilderness_tile":386,
            "preimage":{MAP:sha(pre),TILES:sha(t0),PNG:sha(tile_art)},"source":SOURCE,"signed_art_sha256":ART_SHA,
            "physical": {"road_cells_preserved":len(old),"neutral_access":EXACT_LANE,"dry_candidates":len(candidate),
                         "certified_meadow":len(meadow),"active_cells":points,"new_external_links":0,
                         "shore_water_open":False,"future_road_anchors":sorted(NATIVE_ENDS)},
            "pool_scope":"plain prairie subset, no groups or gender/terrain-specific forms, no saltwater or river",
            "scarlet_day_night":[len(ORDINARY),len(ORDINARY)+1],
            "violet_day_night":[len(ORDINARY)+1,len(ORDINARY)+2],
            "version_difference":"Gulpin only in Violet","time_difference":"Murkrow only in evening or night",
            "unchanged_external_sources":edited_sources,"compose_sibling_slots":sibling_slots,
            "boot":False,"gameplay":False,"full_roster":False,"files":{key:sha(v) for key,v in assets.items()}}
    assets[REPORT]=(json.dumps(report,indent=2)+"\n").encode()
    for name,content in assets.items():
        f=out/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(content)
    fixture=out.parent/(out.name+"-compose-check")
    require(not fixture.exists(),"Use a fresh compose fixture directory")
    (fixture/"Data/blue-paldea-habitat").mkdir(parents=True)
    (fixture/"Data/blue-paldea-habitat/BaseThree.json").write_text(json.dumps({"format":1,"maps":plans+[local]}))
    (fixture/MAP).write_bytes(result)
    (fixture/TILES).write_bytes(serialize(comp))
    (fixture/RUNTIME).write_bytes(rut)
    for mid,root,_receipt,_plan in sibling_specs:
        name=f"Data/Map{mid}.rxdata"
        (fixture/name).write_bytes(child(root,name).read_bytes())
    print("PALDEA_EAST_ONE_PRAIRIE_WALK_STATIC_OK",MID,len(old),len(meadow),len(points),len(new),
          len(updated),"artazon_levincia_gates_camp_shore_neutral")
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","impl","asado","south","out"):cli.add_argument("--"+name,type=Path,required=True)
    a=cli.parse_args()
    stage(a.base,a.archive,a.impl,a.asado,a.south,a.out)
