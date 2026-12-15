"""Certify the Coastal Plaza shore, authentic height edge and painted court stairs."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,RubyData
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_blueberry_coastal_swim import MID,WATER,sand,water
from stage_approved_cove_descent import actor,samples
from stage_approved_opening_art import child,require

BEACH=((14,17),(14,18),(14,19))
CLIFF=(14,20)
WATERBANK=(14,16)
TRAIL=((14,21),(14,22),(14,23),(14,24),(13,24),(12,24),(11,24))
STAIRS=((11,23),(11,22))
COURT={(10,20),(11,20),(12,20),(10,21),(11,21),(12,21),(10,22),(12,22)}
COURT_RGB={(140,139,202),(242,238,230),(197,214,209),(187,204,199),(237,241,230)}
STAIR_RGB={(170,205,225),(155,190,210)}|COURT_RGB
ANCHORS={"reception":((12,22),(11,22),"Paldea: Coastal Plaza trial reception [QA]","PaldeaQABlueberryReception"),
         "lacey":((12,20),(11,20),"Paldea: Coastal Plaza Lacey [QA]","trainer_PALDEA_QA_LACEY")}

def path(c):
    r,g,b=c
    return 127<=r<=183 and (g-r,g-b) in {(40,83),(17,64)} or 172<=r<=218 and r-g==23 and g-b==47

def inspect(art):
    # Read the exact north sand, the illustrated cliff face and its grass side.
    require(all(sum(sand(p) for p in samples(art,xy))>=27 for xy in BEACH),"Wrong Court sandbank")
    face=samples(art,CLIFF)
    require(sum(p==(114,93,60) for p in face)==12 and not any(water(p) for p in face),
            "No visible, single cardinal height edge at the proposed climb")
    require(all(sum(path(p) for p in samples(art,xy))>=27 for xy in TRAIL),"Court-side path blocked")
    require(all(sum(p in STAIR_RGB for p in samples(art,xy))==36 for xy in STAIRS),"Painted stairs moved")
    require(all(sum(p in COURT_RGB for p in samples(art,xy))>=33 for xy in COURT),"Court floor moved")
    require(sum(water(p) for p in samples(art,WATERBANK))==33,"Second angle of sandy shore not signed")

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA destination required")
    sea=json.loads(child(base,"blueberry-coastal-swim-source.json").read_bytes())
    require(sea["tile"]==WATER and sea["ordinary_walking_passage"]==15 and not sea["court_access"] and
            not sea["campaign_installed"] and WATERBANK in set(map(tuple,sea["swim"])),
            "Missing the scoped, swim-only first layer")
    raw=child(base,"Data/Map8083.rxdata").read_bytes()
    require(sha256(raw).hexdigest()==sea["output_sha256"],"The signed Surf layer changed")
    m,(w,h),cells=read_cells(raw)
    old=list(cells)
    drawing,index=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],
                       "exteriores/60-terario-costeiro/mapa.png")
    require((w,h)==tuple(index["tiles"])==(63,63),"Wrong Coastal map")
    inspect(drawing.convert("RGB"))
    size=w*h
    occupied=deepcopy(m.attrs["@events"])
    obs={(e.attrs["@x"],e.attrs["@y"]) for e in occupied.values()}
    dry={(x,y) for x in range(w) for y in range(h) if cells[y*w+x] in (385,386)}
    prior_wet={(x,y) for x in range(w) for y in range(h) if cells[y*w+x]==WATER}
    require(prior_wet==set(map(tuple,sea["swim"])),"Coastal water changed after signature")
    addition=set(BEACH)|set(TRAIL)|set(STAIRS)|COURT
    sites={CLIFF,WATERBANK}|{at for at,*_ in ANCHORS.values()}
    require(not obs&(addition|sites) and not addition&(dry|prior_wet) and
            CLIFF not in addition|prior_wet|dry and (14,16) in prior_wet,"Wrong reserved tile ownership")
    accessible=connected((dry|addition)-obs-sites,TRAIL[0])
    require({stance for _,stance,_,_ in ANCHORS.values()}<=accessible and
            not set(BEACH)&accessible and set(BEACH)<=connected(addition-sites,BEACH[0]),
            "Cliff would bypass earned traversal or obstruct a story actor")
    for x,y in addition:
        i=x+y*w
        require(cells[i]==384 and cells[i+size]==cells[i+size*2]==0,
                "Collision expansion touches an existing tile")
        cells[i]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                                    struct.pack(f"<{len(cells)}H",*cells))
    events=m.attrs["@events"]
    climb_label="Paldea: Coastal Plaza climb [QA]"
    shore_label="Paldea: Coastal Plaza east bank Surf [QA]"
    pages={"climb":(CLIFF,"PaldeaQAKitakamiSign",climb_label,"PaldeaBlueberryCoastalCourt.climb(@event_id,get_character(0))"),
           "return":(WATERBANK,"PaldeaQACoastalSwimMarker",shore_label,"PaldeaBlueberryCoastalSwim.launch(@event_id,get_character(0),:court_bank)")}
    for key,(at,_,label,sprite) in ANCHORS.items():
        pages[key]=(at,sprite,label,f"PaldeaBlueberryCoastalCourt.{key}(@event_id,get_character(0))")
    bindings={}
    for key,(at,sprite,label,script) in pages.items():
        require((base/"Graphics"/"Characters"/(sprite+".png")).is_file(),
                "Exact event graphic is absent: "+sprite)
        page=event_page(sprite=sprite,script=script)
        require(page.attrs["@trigger"]==0,"Court transfers should never auto-fire")
        if key=="return":page.attrs["@through"]=True
        eid=actor(events,at,label.encode("ascii"),[page])
        bindings[key]={"at":at,"id":eid,"label":label}
    result=serialize(m,EVENT_CLASSES)
    same,shape,actual=read_cells(result)
    require(same==m and shape==(w,h) and actual==cells and all(same.attrs["@events"][eid]==ev for eid,ev in occupied.items())
            and {i for i,(a,b) in enumerate(zip(old,actual)) if a!=b}=={x+y*w for x,y in addition},
            "A prior map tile, encounter or event changed")
    source=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaBlueberryCoastalSwim\n" in source and "module PaldeaBlueberryLaceyTrial\n" not in source,
            "Need exact scoped Surf layer before binding the trial")
    qmap="BLUE_PALDEA_BB_LACEY_TRIAL={\n"+",\n".join(f'  {key}:[{MID},{json.dumps(stance)}.freeze,'
          f'{json.dumps(label)}.freeze].freeze' for key,(_,stance,label,_) in ANCHORS.items())+"\n}.freeze\n"
    bank=f"BLUE_PALDEA_COASTAL_SWIM_CLIMB_BANK=[{json.dumps(WATERBANK)}.freeze,{json.dumps(BEACH[0])}.freeze,{json.dumps(shore_label)}.freeze].freeze\n"
    name=f"BLUE_PALDEA_COASTAL_CLIFF={json.dumps(climb_label)}.freeze\n"
    rb=ROOT/"qa/paldea_campaign"
    extra="\n".join((rb/f).read_text(encoding="utf-8") for f in
                    ("paldea_blueberry_lacey_trial.rb","paldea_blueberry_coastal_court.rb"))
    shutil.copytree(base,out)
    (out/"Data/Map8083.rxdata").write_bytes(result)
    target=out/"paldea-opening-starter.rb"
    target.write_text(source+"\n"+qmap+bank+name+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(target)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name!="Map8083.rxdata"),"Unrelated data changed")
    reserves={key:set(map(tuple,rows)) for key,rows in sea["encounter_reservations"].items()}
    reserves["land"]|=addition|{CLIFF}
    reserves["water"].add(WATERBANK)
    (out/"blueberry-coastal-court-source.json").write_text(json.dumps({
        "mapid":MID,"prior_swim_proof_preserved":True,"native_climb":"jumpForward(2), real Dragon Titan receipt",
        "cliff_face":CLIFF,"facing_stances":[BEACH[-1],TRAIL[0]],"court_stairs":STAIRS,
        "addition":sorted(addition),"encounter_reservations":{k:sorted(v) for k,v in reserves.items()},
        "actors":bindings,"lacey_stance":ANCHORS["lacey"][1],"five_question_quiz":True,
        "elite_duel_loaded":False,"engine_tested":False,"campaign_installed":False,
        "map_sha256":sha256(result).hexdigest()},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_BB_COASTAL_COURT_STATIC_OK",len(addition),len(bindings),"trial_bound","duel_sealed")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
