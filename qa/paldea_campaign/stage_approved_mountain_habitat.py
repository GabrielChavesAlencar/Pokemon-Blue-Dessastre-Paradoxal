"""Stage two independent local native rocky/upland habitats with unchanged collision."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT, loads, serialize, table
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_open_world_encounters import assemble_map
from stage_approved_artazon_road import samples
from stage_approved_asado_habitat import EDI, PERIOD, TAG, entrances, sha, terrain
from stage_approved_klawf_approach import START, SEALED_MOUTH
from stage_approved_klawf_den import OUTSIDE
from stage_approved_klawf_outdoors import ACTORS
from stage_approved_opening_art import child, require

TILES="Data/Tilesets.rxdata"
RUNTIME="Data/blue-paldea-habitat/Runtime.rb"
SOUTH=8014
WEST=8018
SOUTH_STOCK=((20,"GROWLITHE",17,17),(30,"MAKUHITA",10,17),(20,"SPOINK",10,17),
             (60,"SHINX",7,12),(50,"SKIDDO",14,17),(20,"YUNGOOS",7,17),
             (5,"PAWMI",7,12),(60,"NACLI",10,17),(1,"CHARCADET",13,17))
WEST_STOCK=((20,"MANKEY",15,19),(20,"PHANPY",13,20),(60,"NUMEL",18,20),(70,"SWABLU",18,20),
            (30,"SKIDDO",14,20),(40,"ROCKRUFF",13,17),(60,"MUDBRAY",16,20),(30,"NYMBLE",14,20),
            (15,"PAWMO",18,20),(1,"CHARCADET",13,20),(30,"CAPSAKID",15,20))
SEEDS={
    SOUTH:("province_03","exteriores/15-paldea-south-area-3/mapa.png",
           "153af60d5beee8eeca2fb200d4ecaec0460ec27503e22b346149622a59df2edf",(68,48),
           "SouthThree8014","south-three-rocky-habitat-source.json",(3,25),
           (25,15,30,22),SOUTH_STOCK,
           "https://bulbapedia.bulbagarden.net/wiki/South_Province_(Area_Three)#Pok%C3%A9mon",
           "https://rotomlabs.net/locations/scarlet-violet/south-province/area-three",
           "ordinary exposed rocky canyon floor; wild Klawf omitted because local section is not proved"),
    WEST:("province_07","exteriores/22-paldea-west-area-1/mapa.png",
          "a94f354cff3f4ad89b7e0bb9e2e0c7e1086c1b0b9fd594229943254354c04654",(109,81),
          "WestOne8018","west-one-upland-habitat-source.json",(47,57),
          (38,54,43,59),WEST_STOCK,
          "https://bulbapedia.bulbagarden.net/wiki/West_Province_(Area_One)#Pok%C3%A9mon",
          "https://www.serebii.net/pokearth/paldea/westprovinceareaone.shtml",
          "dry upland grass terrain; aerial-only exclusives, special ability and discrete groups not replicated"),
}

def data(root,name):
    return json.loads(child(root,name).read_bytes())

def hotspot(rect):
    l,t,r,b=rect
    return {(x,y) for x in range(l,r+1) for y in range(t,b+1)}

def restricted(mid,base,events):
    sectors=[r for row in data(base,"provincial-caves-and-eatery-receipt.json")["maps"]
             if row["mapid"]==mid for r in row["sectors"]]
    owned="cavernas/a05-herba-doce-klawf/mapa.png" if mid==SOUTH else "cavernas/a06-herba-amarga-bombirdier/mapa.png"
    require(sum(row["file"]==owned for row in sectors)==1,"Expected exactly one owned Herba chamber")
    cave=set()
    for sector in sectors:
        a,b=sector["offset"]
        cw,ch=sector["tiles"]
        cave|=hotspot((a,b,a+cw-1,b+ch-1))
    p={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    weather_sector=set()
    if mid==SOUTH:
        art=data(base,"artazon-road-receipt.json")["transfers"][str(SOUTH)]
        den=data(base,"klawf-den-receipt.json")
        require(den["mapid"]==SOUTH and not den["campaign_installed"] and
                art["to"]==8004 and tuple(art["stance"])==(60,18),"South3 access or Titan stage changed")
        strong={(3,25),(12,26),SEALED_MOUTH,tuple(art["stance"]),tuple(art["exit"])}|set(OUTSIDE)
        outdoors=data(base,"klawf-outdoors-receipt.json")["actors"]
        for phase,stance,actor,label in ACTORS:
            proof=outdoors[phase]
            bound=events[proof["actor"]]
            require(tuple(proof["tile"])==actor and tuple(proof["approach"])==stance and actor in p and
                    bound.attrs["@name"]==("Paldea: "+label+" [QA]").encode() and
                    (bound.attrs["@x"],bound.attrs["@y"])==actor,"Klawf challenge actor missing")
            strong|={actor,stance}
        # Clinic, watchtower, cave façade, both named transitions, trail endpoint.
        for area in ((18,19,24,24),(35,9,43,13),(57,15,63,21),(0,23,6,27)):
            weather_sector|=hotspot(area)
    else:
        rows=[r for r in data(base,"legends-trail-story-receipt.json")["events"] if r[0]=="sky"]
        require(len(rows)==5 and all(row[2]==WEST and events[row[3]].attrs["@name"]==row[4].encode()
                                     for row in rows),"Bombirdier event records changed")
        strong={(47,57),(100,62),(68,43),(54,29),(51,73),(47,56)}
        for _kind,_part,_mid,_eid,_name,x,y,sx,sy in rows:
            require((x,y) in p,"Missing original Bombirdier story actor")
            strong.update([(x,y),(sx,sy)])
        # Main stream/bridge, clinic, west ledge camp and southeast district approaches.
        for area in ((33,35,73,42),(30,41,38,46),(42,12,53,18),(69,9,82,16)):
            weather_sector|=hotspot(area)
    return p|strong,cave,weather_sector

def visual(mid,p):
    r,g,b=p
    if mid==WEST:
        return (123<=r<=152 and g-r==38 and r-b==47)
    return p in {(203,176,132),(181,155,104),(145,125,88)} or (
        170<=r<=219 and 38<=r-g<=45 and 36<=g-b<=55)

def compile_zone(mid,base,archive,contract,asado,south,east,out):
    base,archive,contract,asado,south,east=[p.resolve(strict=True) for p in (base,archive,contract,asado,south,east)]
    owner,art_rel,art_sha,extent,name,receipt,anchor,box,pool,source,cross,description=SEEDS[mid]
    key=f"Data/Map{mid}.rxdata"
    png=f"Graphics/Tilesets/PaldeaApprovedGeometry{mid}.png"
    plan=f"Data/blue-paldea-habitat/{name}.json"
    require(not out.exists() and not any(out.resolve().is_relative_to(x) for x in (base,archive,contract,asado,south,east)),
            "Expected fresh QA output root")
    owners=data(ROOT,"qa/mapid_lab/extended_registry.json")["maps"]
    require([n for n,row in owners.items() if row["id"]==mid]==["paldea:sv:"+owner],"Wrong MapID owner")
    img,meta=crop(archive,data(archive,"index.json")["maps"],art_rel)
    img=img.convert("RGB")
    require(meta["sha256"]==art_sha and tuple(meta["tiles"])==extent,"Signed local source art changed")
    before=child(base,key).read_bytes()
    obj,(w,h),cells=read_cells(before)
    require(w>extent[0] and h>=extent[1] and not obj.attrs["@encounter_list"],
            "Unexpected province ID or missing same-map chamber")
    native_stances,cave,registries=restricted(mid,base,obj.attrs["@events"])
    inbound=entrances(base,w,h,mid=mid)
    landings={(x,y) for _owner,_eid,x,y in inbound}
    require(any(src==mid and (x,y) in cave for src,_eid,x,y in inbound),"Expected sealed-by-story native Herba transfer")
    safe=native_stances|landings
    buffer={(x,y) for x,y in hotspot((0,0,w-1,h-1))
            if any(abs(x-a)+abs(y-b)<=2 for a,b in safe)}
    old_dry={(i%w,i//w) for i,c in enumerate(cells[:w*h]) if c==385}
    live=connected(old_dry-{(e.attrs["@x"],e.attrs["@y"]) for e in obj.attrs["@events"].values()},anchor)
    require(anchor in live and not live&cave,"Exterior is not disconnected from native chamber geometry")
    survey={xy for xy in hotspot(box) if sum(visual(mid,px) for px in samples(img,xy))>=(56 if mid==WEST else 48)}
    dry=survey&live
    active=dry-(safe|buffer|cave|registries)
    require(3<=len(active)<=64,f"Only {len(active)} signed usable cells; candidates={len(survey)}, walking={len(dry)}")
    reserve=safe|buffer|cave|registries|(survey-active)
    require(not active&reserve and all(x<extent[0] and y<extent[1] for x,y in active),
            "A protected Titan/camp/shore/transition appears in the encounter footprint")

    t0=child(base,TILES).read_bytes()
    native=loads(t0)
    edited=deepcopy(native)
    slot=obj.attrs["@tileset_id"]
    item=edited[slot]
    require(item.attrs["@id"]==slot and item.attrs["@tileset_name"]==f"PaldeaApprovedGeometry{mid}".encode() and
            all(not row or TAG not in terrain(row.attrs["@terrain_tags"]) for row in native),
            "Shared habitat palette cannot be installed against native table")
    fld=("@passages","@priorities","@terrain_tags")
    p,q,t=(terrain(item.attrs[k]) for k in fld)
    require(len(p)==len(q)==len(t)==386,"Expected unchanged native tile palette")
    for k,arr in zip(fld,(p+[0],q+[0],t+[TAG])):
        item.attrs[k]=table(arr)
    b_png=child(base,png).read_bytes()
    mask=["".join("W" if (x,y) in active else "." for x in range(w)) for y in range(h)]
    final,points=assemble_map(before,map_id=mid,expected_sha256=sha(before),mask=mask,reserved=reserve,
        dry_floor=385,wilderness=386,passages=p+[0],priorities=q+[0],terrain_tags=t+[TAG],
        land_tag=TAG,tileset_png=b_png)
    checked,(nx,ny),after=read_cells(final)
    require((nx,ny)==(w,h) and set(points)==active and
            {i for i,(a,b) in enumerate(zip(cells,after)) if a!=b}=={y*w+x for x,y in active} and
            all(checked.attrs[k]==v for k,v in obj.attrs.items() if k!="@data") and
            (p[385],q[385],t[385])==(0,0,0),"Native movement/story geometry changed")
    pal=serialize(edited)
    require(loads(pal)==edited and len(edited)==len(native)
            and [i for i,(a,b) in enumerate(zip(edited,native)) if a!=b]==[slot],
            "A non-owned shared slot changed")

    known=(
        (8034,asado,"asado-sand-habitat-source.json","Asado8034"),
        (8013,south,"south-two-prairie-habitat-source.json","SouthTwo8013"),
        (8021,east,"east-one-prairie-habitat-source.json","EastOne8021"))
    mixed=deepcopy(native)
    siblings=[]
    plans=[]
    for other,path,rec,profile in known:
        proof=data(path,rec)
        compressed=child(path,f"Data/Map{other}.rxdata").read_bytes()
        m0,_,_=read_cells(compressed)
        num=m0.attrs["@tileset_id"]
        slots=loads(child(path,TILES).read_bytes())
        baseline=proof.get("preimage",proof.get("base"))
        descriptor=data(path,f"Data/blue-paldea-habitat/{profile}.json")
        d,=descriptor["maps"]
        require(baseline[TILES]==sha(t0) and descriptor["format"]==1 and d["map_id"]==other and
                d["map_sha256"]==sha(compressed) and len(slots)==len(native) and num!=slot and num not in siblings and
                [i for i,(a,b) in enumerate(zip(slots,native)) if a!=b]==[num] and
                terrain(slots[num].attrs["@terrain_tags"])[386]==TAG,"Sibling bases/owned palettes differ")
        mixed[num]=slots[num]
        siblings.append(num)
        plans.append(d)
    mixed[slot]=item
    require([i for i,(a,b) in enumerate(zip(mixed,native)) if a!=b]==sorted([slot,*siblings]) and
            len(mixed)==len(native) and loads(serialize(mixed))==mixed,
            "No safe independent multi-region compose")
    own_plan={"map_id":mid,"shape":[w,h],"map_sha256":sha(final),"reserved":sorted(reserve),
              "habitats":[{"method":"land","step_chance":16,"cells":points,
                           "pools":{ed:{time:pool for time in PERIOD} for ed in EDI}}]}
    rt=child(contract,"paldea_habitat_runtime.rb").read_bytes()
    files={key:final,TILES:pal,RUNTIME:rt,plan:(json.dumps({"format":1,"maps":[own_plan]},indent=2)+"\n").encode(),
           "preimage/"+key:before,"preimage/"+TILES:t0,"preimage/"+png:b_png}
    report={"status":"qa_delta_only","scope":description,"map_id":mid,"tileset_slot":slot,
            "shared_tag":TAG,"wilderness_tile":386,"unchanged_tileset_record_count":len(native),
            "signed_art_sha256":art_sha,"source":[source,cross],"preimage":{key:sha(before),TILES:sha(t0),png:sha(b_png)},
            "visual_candidates":len(survey),"native_dry_connected_candidates":len(dry),
            "active_cells":points,"protected_eligible":sorted(dry-active),"known_inbound":inbound,
            "protected_cave_sector_size":len(cave),"owned_original_rock_or_upland_species":pool,
            "both_editions_and_four_periods":True,"reuses_verified_sibling_slots":siblings,
            "new_routes":False,"new_passable_cells":0,"campaign_installed":False,"native_gameplay":False,
            "whole_roster":False,"files":{name:sha(blob) for name,blob in files.items()}}
    files[receipt]=(json.dumps(report,indent=2)+"\n").encode()
    for rel,blob in files.items():
        target=out/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(blob)
    joint=out.parent/(out.name+"-compose-check")
    require(not joint.exists(),"Expected isolated combined fixture")
    (joint/"Data/blue-paldea-habitat").mkdir(parents=True)
    (joint/"Data/blue-paldea-habitat/BaseFour.json").write_text(json.dumps({"format":1,"maps":plans+[own_plan]}))
    (joint/"Data/blue-paldea-habitat/RunPool.json").write_text(json.dumps({"map_id":mid,"rows":pool}))
    (joint/key).write_bytes(final)
    (joint/RUNTIME).write_bytes(rt)
    for other,sibling,_rec,_profile in known:
        other_map=f"Data/Map{other}.rxdata"
        (joint/other_map).write_bytes(child(sibling,other_map).read_bytes())
    print("PALDEA_MOUNTAIN_HABITAT_STATIC_OK",mid,len(survey),len(dry),len(points),len(dry-active),
          len(cave),len(pool),len(native),"unchanged_collision_titan_and_siblings")
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mid",required=True,type=int,choices=tuple(SEEDS))
    for label in ("base","archive","contract","asado","south","east","out"):
        cli.add_argument("--"+label,type=Path,required=True)
    a=cli.parse_args()
    compile_zone(a.mid,a.base,a.archive,a.contract,a.asado,a.south,a.east,a.out)
