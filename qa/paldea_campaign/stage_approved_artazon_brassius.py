"""Add a Sunflora-gated Brassius encounter in the marked Artazon battle court."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_artazon_road import ART, ARTAZON, samples
from stage_approved_artazon_sunflora import neighbors
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

MAP=f"Data/Map{ARTAZON}.rxdata"
COURT={(x,y) for x in range(31,36) for y in range(33,39)}
SPAWN=(31,38)
EXIT=(31,39)
LEADER=(33,34)
STAND=(33,35)
DESK=b"Paldea: Artazon Sunflora registration [QA]"
SCRIPT="PaldeaArtazonBrassius"
TYPE="PALDEA_QA_BRASSIUS"


def outline(out):
    """Original disposable stand-in; the project can later swap the approved sprite."""
    piece=Image.new("RGBA",(28,36))
    d=ImageDraw.Draw(piece)
    d.ellipse((6,4,22,21),fill="#cfab91",outline="#633f33")
    d.polygon([(6,13),(3,3),(12,8),(15,1),(19,8),(24,6),(22,16),(17,11)],
              fill="#547455",outline="#2c4b3b")
    d.rounded_rectangle((6,17,22,32),3,fill="#59475c",outline="#2d3443",width=2)
    d.line(((8,20),(20,31)),fill="#814a72",width=3)
    d.rectangle((7,30,12,35),fill="#292936")
    d.rectangle((16,30,21,35),fill="#292936")
    sheet=Image.new("RGBA",(112,144))
    for y in range(4):
        for x in range(4):
            sheet.paste(piece,(28*x,36*y))
    chars=out/"Graphics"/"Characters"/f"trainer_{TYPE}.png"
    front=out/"Graphics"/"Trainers"/f"{TYPE}.png"
    require(not chars.exists() and not front.exists(),"Would replace an existing Brassius sprite")
    sheet.save(chars)
    piece.resize((112,144),Image.Resampling.NEAREST).save(front)


def transfer(method,xy,direction,fallback=None):
    page=event_page(warp=(ARTAZON,*xy))
    instructions=[(111,0,[12,f"{SCRIPT}.{method}?(@event_id,get_character(0))".encode()]),
                  (201,1,[0,ARTAZON,*xy,direction,0])]
    if fallback:
        instructions.extend([(411,0,[]),(355,1,[fallback])])
    page.attrs["@list"]=[command(*row) for row in [*instructions,(412,0,[]),(0,0,[])]]
    return page


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh fixture")
    d=json.loads(child(base,"artazon-sunflora-receipt.json").read_bytes())
    require(d["mapid"]==ARTAZON and d["count"]==10 and not d["leader_battle"] and
            not d["campaign_installed"], "Expected the guarded Sunflora test")
    pix,meta=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],ART)
    pix=pix.convert("RGB")
    before=child(base,MAP).read_bytes()
    m,(w,h),cells=read_cells(before)
    old,_,restore=read_cells(before)
    events=m.attrs["@events"]
    require(not m.attrs["@encounter_list"] and len(events)==12,"Unexpected earlier events or terrain")
    names={e.attrs["@name"]:e for e in events.values()}
    desk=names[DESK]
    deskpos=(desk.attrs["@x"],desk.attrs["@y"])
    fallback=b"PaldeaArtazonSunflora.run(@event_id,get_character(0),:desk)"
    page,=desk.attrs["@pages"]
    require(any(fallback in e.attrs["@parameters"] for e in page.attrs["@list"]),
            "Cannot identify the original challenge registration event")
    positions={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    floor={(i%w,i//w) for i,t in enumerate(cells[:w*h]) if t==385}
    safe=connected(floor-positions,(1,29))
    approaches=[p for p in neighbors(deskpos) if p in safe]
    require(approaches,"No safe return location at the same owned registration desk")
    ret=approaches[0]
    green=lambda pixel: 100<=pixel[0]<=165 and 165<=pixel[1]<=210 and 90<=pixel[2]<=155 and \
                       pixel[1]>pixel[0]+23 and pixel[1]>pixel[2]+35
    planks=COURT-{LEADER}
    require(not (COURT|{EXIT}) & (floor|positions) and
            all(sum(green(c) for c in samples(pix,p))>=30 for p in COURT|{EXIT}) and
            connected((floor|planks)-positions,SPAWN)==planks and STAND in planks,
            "Painted arena is not an independent reviewed sector")
    for x,y in planks:
        i=x+y*w
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"New pitch overlaps an existing terrain layer")
        cells[i]=385
    page.attrs["@list"]=transfer("court",SPAWN,8,fallback).attrs["@list"]
    out_event=actor(events,EXIT,b"Paldea: Exit Brassius's court [QA]",
                    [transfer("leave_court",ret,2)])
    boss=actor(events,LEADER,b"Paldea: Brassius at the Artazon battle court [QA]",[event_page(
        script=f"{SCRIPT}.match(@event_id,get_character(0))",sprite=f"trainer_{TYPE}")])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                              struct.pack(f"<{len(cells)}H",*cells))
    built=serialize(m,EVENT_CLASSES)
    checked,_,after=read_cells(built)
    require(checked==m and all(events[eid]==e for eid,e in old.attrs["@events"].items()
            if e.attrs["@name"]!=DESK) and {j for j,(a,b) in enumerate(zip(restore,after)) if a!=b}==
            {x+y*w for x,y in planks},"Existing Sunflora, encounters or passages changed")
    shutil.copytree(base,out)
    (out/MAP).write_bytes(built)
    outline(out)
    rb=child(out,"paldea-opening-starter.rb")
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+
        (ROOT/"qa/paldea_campaign/paldea_artazon_brassius.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=MAP),"An unrelated map or shared metadata changed")
    (out/"artazon-brassius-receipt.json").write_text(json.dumps({
        "mapid":ARTAZON,"entrance_guard":"ten Sunflora registered and returned",
        "court_cells":len(planks),"leader_event":boss,"return_event":out_event,
        "reward":"Regional badge / MT020 Trailblaze","sprite":"original QA stand-in",
        "engine_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_ARTAZON_BRASSIUS_STATIC_OK",ARTAZON,len(planks))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    opts=parser.parse_args()
    stage(opts.base,opts.archive,opts.out)
