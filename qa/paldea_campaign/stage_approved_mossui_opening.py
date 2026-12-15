"""Stage the original first Mossui battle and gated center lobby in isolated QA."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_mossui_center import MOSSUI, ARRIVAL, INSIDE_CAP, OUTSIDE_CAP, FRONT, COUNTER
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

CARMINE=(14,16)
KIERAN=(16,17)
CARETAKER=(45,10)
FIGURES={
    "trainer_PALDEA_QA_CARMINE":("#652d52","#3a314b","#c18877"),
    "PaldeaQAKieran":("#8174a7","#534170","#d5a385"),
    "PaldeaQAMossuiCaretaker":("#7f8675","#a8a5a4","#c99471"),
}


def draw(out):
    for name,(coat,hair,skin) in FIGURES.items():
        cell=Image.new("RGBA",(28,36))
        p=ImageDraw.Draw(cell)
        p.rounded_rectangle((5,16,23,30),4,fill=coat,outline="#303145",width=2)
        p.rounded_rectangle((6,2,21,18),6,fill=hair,outline="#2e3242")
        p.rounded_rectangle((8,6,19,18),3,fill=skin)
        p.point((11,11),fill="#353244")
        p.point((16,11),fill="#353244")
        p.rectangle((8,29,12,34),fill="#343454")
        p.rectangle((16,29,20,34),fill="#343454")
        atlas=Image.new("RGBA",(112,144))
        for y in range(4):
            for x in range(4):
                atlas.paste(cell,(x*28,y*36))
        char=out/"Graphics/Characters"/(name+".png")
        require(not char.exists(),"An existing graphic would be overwritten")
        atlas.save(char)
        if name.startswith("trainer_"):
            port=out/"Graphics/Trainers/PALDEA_QA_CARMINE.png"
            require(not port.exists(),"An existing trainer graphic would be overwritten")
            port.parent.mkdir(parents=True,exist_ok=True)
            cell.resize((112,144),Image.Resampling.NEAREST).save(port)


def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    q=json.loads(child(base,"mossui-center-survey.json").read_bytes())
    require(q["mapid"]==MOSSUI and q["new_portals"]==0 and q["sleep_rooms_added"]==0 and
            not q["campaign_installed"],"Expected approved lobby before any story binding")
    rel=f"Data/Map{MOSSUI}.rxdata"
    raw=child(base,rel).read_bytes()
    m,(w,h),cells=read_cells(raw)
    prior,_,_=read_cells(raw)
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require(FRONT in connected(walk-{CARMINE,KIERAN},(1,30)) and
            COUNTER in connected(walk-{CARETAKER},ARRIVAL),"New actors would obstruct the physical path")
    require(not ({CARMINE,KIERAN,CARETAKER,OUTSIDE_CAP,INSIDE_CAP}&occupied) and
            CARMINE in walk and KIERAN in walk and CARETAKER in walk and
            OUTSIDE_CAP not in walk and INSIDE_CAP not in walk,"An actor or threshold is misaligned")
    ids={}
    for key,at,label,sprite,body in [
        ("carmine",CARMINE,"Carmine at the Mossui Community Center","trainer_PALDEA_QA_CARMINE",
         "PaldeaMossuiRuntime.on_carmine(@event_id,get_character(0))"),
        ("kieran",KIERAN,"Kieran at the Mossui Community Center","PaldeaQAKieran",
         "PaldeaMossuiRuntime.on_kieran(@event_id,get_character(0))"),
        ("caretaker",CARETAKER,"Mossui Community Center caretaker","PaldeaQAMossuiCaretaker",
         "PaldeaMossuiRuntime.on_caretaker(@event_id,get_character(0))"),
    ]:
        p=event_page(script=body,sprite=sprite)
        ids[key]=actor(m.attrs["@events"],at,("Paldea: "+label+" [QA]").encode(),[p])
    for key,at,landing,face,label in [
        ("enter",OUTSIDE_CAP,ARRIVAL,8,"Mossui Community Center entrance"),
        ("leave",INSIDE_CAP,FRONT,2,"Mossui Community Center exit"),
    ]:
        p=event_page(warp=(MOSSUI,*landing))
        guard=f"PaldeaMossuiRuntime.door?(@event_id,get_character(0),:{key})"
        p.attrs["@list"]=[command(*line) for line in [(111,0,[12,guard.encode()]),
                        (201,1,[0,MOSSUI,*landing,face,0]),(412,0,[]),(0,0,[])]]
        ids[key]=actor(m.attrs["@events"],at,("Paldea: "+label+" [QA]").encode(),[p])
        require(p.attrs["@trigger"]==0,"Doors cannot open on passive touch")
    new=serialize(m,EVENT_CLASSES)
    read,_,actual=read_cells(new)
    require(read==m and actual==cells and all(read.attrs["@events"][k]==v for k,v in prior.attrs["@events"].items()),
            "Earlier events or Mossui terrain changed")
    shutil.copytree(base,out)
    (out/rel).write_bytes(new)
    draw(out)
    rb=child(out,"paldea-opening-starter.rb")
    patch=ROOT/"qa/paldea_campaign"
    original=rb.read_text(encoding="utf-8")
    require("module PaldeaKitakamiVisit\n" in original and "module PaldeaMossuiRuntime\n" not in original,
            "Missing first trip runtime or duplicate Mossui patch")
    rb.write_text(original+"\n"+"\n".join((patch/f).read_text(encoding="utf-8") for f in (
        "paldea_mossui_opening.rb","paldea_mossui_runtime.rb")),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes()
                for p in (base/"Data").iterdir() if p.name!=Path(rel).name),"Unrelated data changed")
    (out/"mossui-opening-source.json").write_text(json.dumps({
        "mapid":MOSSUI,"actors":ids,"guarded_doors":2,"rest_added":False,"roto_stick_added":False,
        "campaign_installed":False,"engine_tested":False,"sprites":"original QA placeholders",
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_MOSSUI_OPENING_STATIC_OK",len(ids),"no_rest_no_roto_stick")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.out)
