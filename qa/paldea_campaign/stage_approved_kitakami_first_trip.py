"""Bind only Briar's first trip and the two guarded edges of the surveyed road."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_kitakami_road import ROAD, MOSSUI
from stage_approved_opening_art import child, require

SCHOOL=8031
SPRITE="PaldeaQABriar"
# code, map, player stance, actor/threshold, event name, optional warp
PLAN=[
    ("invitation",SCHOOL,(18,13),(18,12),"Briar at the Academy",(ROAD,27,59,8)),
    ("briefing",ROAD,(27,59),(28,59),"Briar on Kitakami Road",None),
    ("to_town",ROAD,(41,21),(41,20),"Kitakami Road toward Mossui",(MOSSUI,1,30,8)),
    ("to_road",MOSSUI,(1,30),(1,31),"Mossui toward Kitakami Road",(ROAD,41,21,2)),
]


def sprite(out):
    # Basic original QA stand-in, clearly not the official character artwork.
    sheet=Image.new("RGBA",(112,144))
    for d in range(4):
        for i in range(4):
            x,y=i*28,d*36
            cell=Image.new("RGBA",(28,36))
            p=ImageDraw.Draw(cell)
            p.rounded_rectangle((5,3,22,24),6,fill="#674c6f",outline="#3d344e",width=2)
            p.rounded_rectangle((5,17,23,31),4,fill="#527b81",outline="#354958",width=2)
            if d!=3:
                p.rounded_rectangle((8,7,20,20),4,fill="#d9ae91")
                for ex in ({0:(11,16),1:(11,),2:(17,)}[d]):
                    p.point((ex,12),fill="#312e45")
            stride=(0,-2,0,2)[i]
            p.rectangle((8,29,12,33+stride),fill="#323447")
            p.rectangle((16,29,20,33-stride),fill="#323447")
            sheet.paste(cell,(x,y))
    target=out/"Graphics/Characters"/(SPRITE+".png")
    require(not target.exists(),"Existing art cannot be overwritten")
    sheet.save(target)


def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    survey=json.loads(child(base,"kitakami-road-survey.json").read_bytes())
    require(survey["transfers"]==0 and not survey["campaign_installed"] and
            set(survey["roads"])=={str(ROAD),str(MOSSUI)},"Expected previously sealed two-map survey")
    data={}
    for mid in (SCHOOL,ROAD,MOSSUI):
        rel=f"Data/Map{mid}.rxdata"
        m,(w,h),cells=read_cells(child(base,rel).read_bytes())
        data[mid]=(rel,m,cells,deepcopy(m.attrs["@events"]),
                   {(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385})
        if mid!=SCHOOL:
            require(not m.attrs["@events"] and not m.attrs["@encounter_list"],
                    "A different fixture has claimed a Kitakami map")
    summary={}
    for key,mid,stance,spot,label,destination in PLAN:
        rel,m,cells,old,floor=data[mid]
        require(stance in floor and abs(spot[0]-stance[0])+abs(spot[1]-stance[1])==1,
                "An interaction lost its physical stance")
        require(not any((e.attrs["@x"],e.attrs["@y"])==spot for e in old.values()),
                "An existing story event occupies Briar's position")
        if key in ("to_town","to_road"):
            entry=survey["roads"][str(mid)]
            require(list(stance)==entry["stance"] and list(spot)==entry["closed_threshold"] and spot not in floor,
                    "The event must sit on the verified closed boundary, not on the road")
        if key=="invitation":
            require(stance in connected(floor-{spot},(20,19)) and (20,12) in connected(floor-{spot},(20,19)),
                    "The NPC blocks the entrance or Nemona")
        if key=="briefing":
            require((41,21) in connected(floor-{spot},stance),"Briar blocks the road")
        if destination:
            dest,x,y,dir=destination
            require((x,y) in data[dest][4] and all((x,y)!=s for _,mp,_,s,_,_ in PLAN if mp==dest),
                    "Destination not a free, reviewed tile")
            p=event_page(warp=(dest,x,y),**({"sprite":SPRITE} if key=="invitation" else {}))
            guard=("choose_trip?(@event_id,get_character(0))" if key=="invitation" else
                   f"on_road?(@event_id,get_character(0),:{key})")
            p.attrs["@list"]=[command(*row) for row in
                [(111,0,[12,("PaldeaKitakamiVisit."+guard).encode()]),
                 (201,1,[0,dest,x,y,dir,0]),(412,0,[]),(0,0,[])]]
        else:
            p=event_page(script="PaldeaKitakamiVisit.on_briefing(@event_id,get_character(0))",sprite=SPRITE)
        eid=actor(m.attrs["@events"],spot,("Paldea: "+label+" [QA]").encode(),[p])
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Require active interaction on an adjacent square")
        summary[key]={"mapid":mid,"event":eid,"stance":stance,"loc":spot,"destination":destination}
    shutil.copytree(base,out)
    for mid,(rel,m,cells,old,_) in data.items():
        raw=serialize(m,EVENT_CLASSES)
        actual,_,terrain=read_cells(raw)
        require(actual==m and terrain==cells and all(m.attrs["@events"][k]==v for k,v in old.items()),
                "Earlier terrain or story was overwritten")
        (out/rel).write_bytes(raw)
    script=child(out,"paldea-opening-starter.rb")
    scripts=ROOT/"qa/paldea_campaign"
    original=script.read_text(encoding="utf-8")
    for name,mod in [("paldea_expansion_gate.rb","PaldeaExpansionGate"),
                     ("paldea_kitakami_visit.rb","PaldeaKitakamiVisit")]:
        require("module "+mod+"\n" not in original,"A DLC runtime was already attached")
        original+="\n"+(scripts/name).read_text(encoding="utf-8")
    script.write_text(original,encoding="utf-8")
    sprite(out)
    subprocess.run(["ruby","-c",str(script)],check=True)
    approved={v[0].split("/")[-1] for v in data.values()}
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes()
                for f in (base/"Data").iterdir() if f.name not in approved),"Other data changed")
    (out/"kitakami-first-trip-source.json").write_text(json.dumps({
        "events":summary,"conditional_transfers":3,"community_center_open":False,
        "return_to_academy_added":False,"campaign_installed":False,"engine_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KITAKAMI_FIRST_TRIP_STATIC_OK",len(summary),"no_community_center")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.out)
