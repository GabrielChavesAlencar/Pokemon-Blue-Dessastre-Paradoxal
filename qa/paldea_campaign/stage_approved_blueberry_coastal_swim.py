"""Stage the signed Coastal swim lane without arming the island's court."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
from PIL import Image,ImageDraw

from build_johto_events import EVENT_CLASSES,event_page
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,RubyData,table
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import loads,serialize,table as decode
from stage_approved_cove_descent import actor,samples
from stage_approved_opening_art import child,require

MID=8083
SPRITE="PaldeaQACoastalSwimMarker"
WATER=387  # 386 belongs to the separate Coastal land encounter overlay.
LAND_TAGS={0,1,2,3,8,10,12,13,14,15}
ENTRY=(22,40)
SPOTS={"shore":((21,38),(21,39)), "island":((10,15),(10,16))}


def water(color):
    r,g,b=color
    return 50<=r<=90 and g-r==68 and b-g==22


def sand(color):
    r,g,b=color
    return 182<=r<=234 and r-g==20 and g-b==45


def ledger(tile,name):
    v=tile.attrs[name]
    length=(len(v.data)-20)//2
    require(length in (386,387),"Existing Coastal tileset extension is not recognized")
    return list(decode(v,1,length,1,1))


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a new QA staging directory")
    prior=json.loads(child(base,"blueberry-campus-story-source.json").read_bytes())
    require(prior["league_enrolment"] and not prior["league_trials"] and not prior["campaign_installed"],
            "Old campus story binding missing or already superseded")
    raw=child(base,"Data/Map8083.rxdata").read_bytes()
    m,(w,h),cells=read_cells(raw)
    old_cells=list(cells)
    size=w*h
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([key for key,row in registry.items() if row["id"]==MID]==["paldea:sv:coastal_biome"],
            "Changed central Map8083 owner")
    occupants=deepcopy(m.attrs["@events"])
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in occupants.values()}
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    img,meta=crop(archive,index,"exteriores/60-terario-costeiro/mapa.png")
    require((w,h)==tuple(meta["tiles"])==(63,63),"Coastal signed geometry changed")
    art=img.convert("RGB")
    land={(x,y) for x in range(w) for y in range(h) if cells[y*w+x] in (385,386)}
    bounds={(x,y) for x in range(1,33) for y in range(13,39)
            if sum(water(p) for p in samples(art,(x,y)))>=27}
    wet=connected(bounds,SPOTS["shore"][0])
    require(wet<=bounds and SPOTS["island"][0] in wet and len(wet)==339 and not wet&(land|occupied),
            "Painted water route changed or would overwrite a dry/scene cell")
    bank={(x,y) for x in range(8,15) for y in range(16,19)
          if sum(sand(p) for p in samples(art,(x,y)))>=27}
    pocket=connected(bank,SPOTS["island"][1])
    require(pocket<=bank and len(pocket)==5 and not pocket&(land|wet|occupied),
            "The approved island beach has no isolated, dry landing")
    old_open=connected(land-occupied,ENTRY)
    require(ENTRY in land and SPOTS["shore"][1] in old_open and
            not (pocket&connected((land|pocket)-occupied,ENTRY)),
            "Coastal class approach no longer reaches the water or a land shortcut exists")
    require(q_spot_frontages(wet,land|pocket),"Unexpected Shore launch direction")
    for ground,new_id in ((pocket,385),(wet,WATER)):
        for x,y in ground:
            i=x+y*w
            require(cells[i]==384 and cells[i+size]==cells[i+2*size]==0,"A prior terrain plane would change")
            cells[i]=new_id
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                                    struct.pack(f"<{len(cells)}H",*cells))
    markers={}
    for key,(at,stance) in SPOTS.items():
        title=f"Paldea: Coastal Surf {key} [QA]"
        page=event_page(sprite=SPRITE,script=f"PaldeaBlueberryCoastalSwim.launch(@event_id,get_character(0),:{key})")
        require(page.attrs["@trigger"]==0,"A launch must be intentionally activated")
        page.attrs["@through"]=True
        eid=actor(m.attrs["@events"],at,title.encode("ascii"),[page])
        markers[key]={"id":eid,"direction":8,"label":title,"at":at,"stance":stance}

    original=loads(child(base,"Data/Tilesets.rxdata").read_bytes())
    tiles=deepcopy(original)
    slot=m.attrs["@tileset_id"]
    tile=tiles[slot]
    require(tile.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8083" and
            [i for i,t in enumerate(tiles) if t is not None and t.attrs["@tileset_name"]==
             b"PaldeaApprovedGeometry8083"]==[slot],"Water tag would change a shared tileset role")
    passages=ledger(tile,"@passages")
    priorities=ledger(tile,"@priorities")
    tags=ledger(tile,"@terrain_tags")
    require(len(passages)==len(priorities)==len(tags) and passages[384:386]==[15,0] and tags[384:386]==[0,0] and
            (len(tags)==386 or tags[386] in LAND_TAGS),"Unexpected blocked/floor/land palette")
    if len(tags)==386:
        passages.append(15)
        priorities.append(0)
        tags.append(0)
    for name,values,new in (("@passages",passages,15),("@priorities",priorities,0),("@terrain_tags",tags,7)):
        tile.attrs[name]=table(values+[new])
    compiled=serialize(tiles)
    require(loads(compiled)==tiles and len(tiles)==len(original) and
            all(tiles[i]==original[i] for i in range(len(tiles)) if i!=slot),"Shared table shape or another tileset changed")

    payload=serialize(m,EVENT_CLASSES)
    parsed,shape,result=read_cells(payload)
    require(parsed==m and shape==(w,h) and result==cells and
            {i for i,(a,b) in enumerate(zip(old_cells,result)) if a!=b}=={y*w+x for x,y in wet|pocket} and
            all(parsed.attrs["@events"][eid]==e for eid,e in occupants.items()),"Unrelated native map content changed")
    script=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaBlueberryCampus\n" in script and "module PaldeaBlueberryCoastalSwim\n" not in script,
            "Unexpected source runtime")
    shutil.copytree(base,out)
    # A visible, through buoy rather than an empty event: ordinary XP action
    # events directly ahead can be triggered without blocking Surf's first tile.
    path=out/"Graphics/Characters"/(SPRITE+".png")
    require(not path.exists(),"A previous Coastal marker already exists")
    art_mark=Image.new("RGBA",(128,128))
    brush=ImageDraw.Draw(art_mark)
    for j in range(4):
        for i in range(4):
            x,y=32*i,32*j
            brush.ellipse((x+10,y+22,x+22,y+29),fill="#e6b960",outline="#654830",width=2)
            brush.rectangle((x+14,y+17,x+17,y+24),fill="#b74b3e")
    art_mark.save(path)
    (out/"Data/Map8083.rxdata").write_bytes(payload)
    (out/"Data/Tilesets.rxdata").write_bytes(compiled)
    bindings="BLUE_PALDEA_COASTAL_SWIM={\n"+",\n".join(f'  {site}:[{json.dumps(row["at"])}.freeze,'
         f'{json.dumps(row["stance"])}.freeze,{json.dumps(row["label"])}.freeze].freeze' for site,row in markers.items())+"\n}.freeze\n"
    runtime=(ROOT/"qa/paldea_campaign/paldea_blueberry_coastal_swim.rb").read_text(encoding="utf-8")
    target=out/"paldea-opening-starter.rb"
    target.write_text(script+"\n"+bindings+runtime,encoding="utf-8")
    subprocess.run(["ruby","-c",str(target)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {"Map8083.rxdata","Tilesets.rxdata"}),"A non-Coastal map or data table changed")
    (out/"blueberry-coastal-swim-source.json").write_text(json.dumps({"mapid":MID,"slot":slot,"tile":WATER,
        "actual_surf_receipt":"PaldeaLegendsTrail.swim_receipt?","native_surf_terrain_tag":7,"ordinary_walking_passage":15,"swim":sorted(wet),
        "island_bank":sorted(pocket),"approaches":markers,"previous_dry_walkable_unchanged":True,
        "encounter_reservations":{"land":[stance for _,stance in SPOTS.values()],
                                  "water":[tile for tile,_ in SPOTS.values()]},
        "previous_encounters_unchanged":True,"court_access":False,"campaign_installed":False,"engine_tested":False,
        "input_sha256":sha256(raw).hexdigest(),"output_sha256":sha256(payload).hexdigest()},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_BB_COASTAL_SWIM_STATIC_OK",len(wet),len(pocket),len(markers),"court_sealed")


def q_spot_frontages(wet,dry):
    return all((x,y) in wet and (a,b) in dry and (x,y)==(a,b-1)
               for (x,y),(a,b) in SPOTS.values())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): parser.add_argument("--"+n,type=Path,required=True)
    args=parser.parse_args()
    stage(args.base,args.archive,args.out)
