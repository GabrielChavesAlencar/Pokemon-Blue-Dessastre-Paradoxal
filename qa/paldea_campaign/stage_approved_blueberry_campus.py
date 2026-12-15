"""Wire the reviewed Blueberry clubhouse door, tutorial, donation and cafeteria meeting."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

DECK,PLAZA,CLUB,DORM,CAFE,CLASSROOM=8081,8086,8088,8089,8090,8091
ROUTES={"club":(CLUB,16,19,8),"dorm":(DORM,11,13,8),"cafeteria":(CAFE,18,19,8)}
ACTORS={
  "deck":(DECK,(34,34),(33,34),"Blueberry campus reception","PaldeaQABlueberryReception"),
  "club_exit":(CLUB,(16,20),(16,19),"League Club return to reception",""),
  "club_drayton":(CLUB,(18,17),(18,18),"Drayton introduces the League Club","PaldeaQADrayton"),
  "support_terminal":(CLUB,(6,14),(7,14),"Blueberry League Club support terminal",""),
  "dorm_exit":(DORM,(11,14),(11,13),"Dormitory return to reception",""),
  "bed":(DORM,(7,8),(7,9),"Blueberry student dormitory bed",""),
  "cafeteria_exit":(CAFE,(18,20),(18,19),"Cafeteria return to reception",""),
  "cafeteria_drayton":(CAFE,(14,11),(15,11),"Drayton welcomes new Blueberry League challenger","PaldeaQADrayton"),
  "cafeteria_kieran":(CAFE,(21,11),(20,11),"Kieran at the Blueberry League meeting","PaldeaQAKieran"),
  "class_exit":(CLASSROOM,(22,19),(22,18),"Classroom 1-4 return to reception",""),
}

def script(src):
    return (355,0,[src.encode("ascii")])

def transfer(test,destination):
    return [(111,0,[12,test.encode("ascii")]),(201,1,[0,*destination,0]),(412,0,[])]

def patch(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA destination required")
    terrain=json.loads(child(base,"blueberry-campus-terrain.json").read_bytes())
    require(terrain["new_approved_arts_mounted"]==4 and terrain["portals"]==0 and not terrain["campaign_installed"],
            "Four signed campus rooms are required")
    plaza=json.loads(child(base,"blueberry-plaza-story-source.json").read_bytes())
    greeting=plaza["events"]["drayton"]
    source=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaBlueberryPlazaStory\n" in source and "module PaldeaBlueberryCampus\n" not in source,
            "Missing court battle prerequisite")
    maps={}
    for mid in (DECK,PLAZA,CLUB,DORM,CAFE,CLASSROOM):
        native,(w,h),cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        original=native.attrs["@events"]
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in original.values()}
        props={loc for mp,loc,*_ in ACTORS.values() if mp==mid}
        floor={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        required={loc for mp,_,loc,*_ in ACTORS.values() if mp==mid}
        if mid==DECK:
            required|={(35,35),(33,33),(32,34)}
        require(not occupied&props,"An existing room or deck actor would be removed")
        if required:
            entry=next(iter(required))
            require(entry in floor and required<=connected(floor-occupied-props,entry),
                    "Campus entrance, reception or an interaction is obstructed: "+str(mid))
        maps[mid]=(native,(w,h),cells,deepcopy(original))
    events=maps[PLAZA][0].attrs["@events"]
    match=events[greeting["id"]]
    require([match.attrs["@x"],match.attrs["@y"]]==greeting["xy"] and
            match.attrs["@name"]==greeting["name"].encode("ascii"),"Changed Plaza Drayton")
    page,=match.attrs["@pages"]
    first,last=page.attrs["@list"]
    require(first.attrs["@code"]==355 and last.attrs["@code"]==0 and
            first.attrs["@parameters"]==[b"PaldeaBlueberryPlazaStory.drayton(@event_id,get_character(0))"],
            "Original Drayton event script was replaced")
    page.attrs["@list"]=[command(*r) for r in transfer("PaldeaBlueberryCampus.escort?(@event_id,get_character(0))",
                                               ROUTES["club"])+[(0,0,[])]]
    manifest={}
    for key,(mid,at,stance,title,sprite) in ACTORS.items():
        require(abs(at[0]-stance[0])+abs(at[1]-stance[1])==1,"Bad interaction frontage")
        identity="Paldea: "+title+" [QA]"
        page=event_page(sprite=sprite,script="nil")
        if key=="deck":
            commands=[script("PaldeaBlueberryCampus.choose(@event_id,get_character(0))")]
            for dest,go in ROUTES.items():
                commands+=transfer("PaldeaBlueberryCampus.destination?(@event_id,get_character(0),:"+dest+")",go)
        elif key.endswith("_exit"):
            commands=transfer("PaldeaBlueberryCampus.return?(@event_id,get_character(0),:"+key+")",(DECK,33,34,6))
        elif key=="bed":
            commands=[script("PaldeaBlueberryCampus.rest(@event_id,get_character(0))")]
        else:
            commands=[script("PaldeaBlueberryCampus.scene(@event_id,get_character(0),:"+key+")")]
        page.attrs["@list"]=[command(*r) for r in commands+[(0,0,[])]]
        require(page.attrs["@trigger"]==0 and not page.attrs["@through"],"Campus event is not action-only")
        eid=actor(maps[mid][0].attrs["@events"],at,identity.encode("ascii"),[page])
        manifest[key]={"mapid":mid,"id":eid,"label":identity,"at":at,"stance":stance}
    shutil.copytree(base,out)
    for mid,(m,shape,cells,prior) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        actual,shape2,data=read_cells(raw)
        changed={greeting["id"]} if mid==PLAZA else set()
        require(m==actual and shape==shape2 and cells==data and all(actual.attrs["@events"][id]==e
                for id,e in prior.items() if id not in changed),"Previously staged events or collision data changed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    table="BLUE_PALDEA_BB_CAMPUS={\n"+",\n".join(f'  {k}:[{v["mapid"]},{json.dumps(v["stance"])}.freeze,'
          f'{json.dumps(v["label"])}.freeze].freeze' for k,v in manifest.items())+"\n}.freeze\n"
    body=(ROOT/"qa/paldea_campaign/paldea_blueberry_campus.rb").read_text(encoding="utf-8")
    safety=out/"paldea-opening-starter.rb"
    safety.write_text(source+"\n"+table+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(safety)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
            if p.name not in {f"Map{mid}.rxdata" for mid in maps}),"An unrelated regional map changed")
    (out/"blueberry-campus-story-source.json").write_text(json.dumps({
        "script_bindings":manifest,"reachable_rooms":list(ROUTES),"classroom_entry":False,
        "escort":True,"tutorial_grants_bp":200,"baseball_contribution_bp":150,
        "league_enrolment":True,"league_trials":False,"campaign_installed":False,"engine_tested":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_BB_CAMPUS_STORY_STATIC_OK",len(manifest),len(ROUTES))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    patch(a.base,a.out)
