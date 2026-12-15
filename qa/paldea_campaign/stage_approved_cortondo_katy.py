"""Bind Katy to the court painted in Cortondo, after its Olive Roll runtime."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image,ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_cortondo_court import MID
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from stage_approved_cortondo_trial import RECEPTION_PALETTE,warp
from stage_approved_cove_descent import actor,samples
from stage_approved_opening_art import child,require

COURT={(x,y) for x in range(33,39) for y in (17,18,19)}
ESCORT=(94,9)
COURT_SPAWN=(34,18)
RECEPTION_SPAWN=(94,10)
LEADER=(36,17)
EXIT=(34,19)
BATTLE_FLOOR={(195,146,120),(245,228,212),(219,203,124)}

def art(out):
    # An original QA placeholder, not an asset from the reference game.
    chars=out/"Graphics"/"Characters"
    trainers=out/"Graphics"/"Trainers"
    trainers.mkdir(exist_ok=True)
    glyph=Image.new("RGBA",(28,36))
    d=ImageDraw.Draw(glyph)
    d.ellipse((5,3,22,20),fill="#653e45",outline="#422d3b",width=2)
    d.ellipse((8,7,20,20),fill="#daa27e")
    d.polygon([(14,0),(19,0),(22,8),(10,8)],fill="#f2dbb4",outline="#a57568")
    d.ellipse((10,11,11,12),fill="#452f36")
    d.ellipse((17,11,18,12),fill="#452f36")
    d.rounded_rectangle((5,17,23,30),3,fill="#8c5263",outline="#4b3442",width=2)
    d.rectangle((10,20,18,28),fill="#eacda7")
    d.rectangle((8,30,12,34),fill="#4b3442")
    d.rectangle((16,30,20,34),fill="#4b3442")
    sheet=Image.new("RGBA",(112,144))
    for row in range(4):
        for col in range(4): sheet.paste(glyph,(28*col,36*row))
    sheet.save(chars/"trainer_PALDEA_QA_KATY.png")
    glyph.resize((112,144),Image.Resampling.NEAREST).save(trainers/"PALDEA_QA_KATY.png")

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    prior=json.loads(child(base,"cortondo-trial-receipt.json").read_bytes())
    route=json.loads(child(base,"cortondo-approach-receipt.json").read_bytes())
    require(prior["mapid"]==MID and not prior["badge_enabled"] and not prior["campaign_installed"] and
            len(route["roads"])==2 and not route["campaign_installed"],"Missing guarded Cortondo chain")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    bm,_=crop(archive,idx,"exteriores/04-cortondo/mapa.png")
    lobby,_=crop(archive,idx,"interiores/09-paldea-09-recepcao-cortondo/mapa.png")
    city=bm.convert("RGB")
    lobby=lobby.convert("RGB")
    n=f"Data/Map{MID}.rxdata"
    data=child(base,n).read_bytes()
    m,(w,h),cells=read_cells(data)
    old,_,restore=read_cells(data)
    require((w,h)==(110,50) and not m.attrs["@encounter_list"],"Unexpected Cortondo grid")
    rows=m.attrs["@events"]
    floor={(i%w,i//w) for i,value in enumerate(cells[:w*h]) if value==385}
    reservation=COURT-{LEADER,EXIT}
    expanded={(93,10),(94,10)}
    require(all(sum(v in BATTLE_FLOOR for v in samples(city,p))>=33 for p in COURT) and
            all(sum(v in RECEPTION_PALETTE for v in samples(lobby,(x-75,y-2)))>=34 for x,y in expanded),
            "Court or escort would overwrite non-walkable art")
    require(not (floor & COURT) and ESCORT not in floor and
            connected(floor|expanded|reservation,COURT_SPAWN)==reservation and
            RECEPTION_SPAWN in connected(floor|expanded,(90,19)),
            "Battle court is not separated from reception or town")
    additions=(expanded|reservation)-floor
    for x,y in additions:
        i=x+y*w
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Battle sector overwrites existing terrain")
        cells[i]=385
    add=lambda xy,label,p: actor(rows,xy,("Paldea: "+label+" [QA]").encode(),[p])
    script="PaldeaKatyCourt"
    changed={
      "escort":add(ESCORT,"Cortondo battle escort",warp(
          (f"{script}.enter?(@event_id,get_character(0))",COURT_SPAWN,6))),
      "return":add(EXIT,"return to Cortondo reception",warp(
          (f"{script}.leave?(@event_id,get_character(0))",RECEPTION_SPAWN,2))),
    }
    p=warp((f"{script}.match?(@event_id,get_character(0))",RECEPTION_SPAWN,2))
    p.attrs["@graphic"].attrs["@character_name"]=b"trainer_PALDEA_QA_KATY"
    changed["leader"]=add(LEADER,"Katy at the Cortondo battle court",p)
    require(all(rows[k]==v for k,v in old.attrs["@events"].items()),"Changed prior trial actors")
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    raw=serialize(m,EVENT_CLASSES)
    after,_,got=read_cells(raw)
    require(after==m and {i for i,(x,y) in enumerate(zip(restore,got)) if x!=y}=={x+y*w for x,y in additions},
            "Unexpected battle sector changes")
    shutil.copytree(base,out)
    (out/n).write_bytes(raw)
    art(out)
    rb=child(out,"paldea-opening-starter.rb")
    src=ROOT/"qa/paldea_campaign"
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+"\n".join((src/f).read_text(encoding="utf-8")
                  for f in ("paldea_cortondo_katy.rb","paldea_cortondo_katy_court.rb")),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name!=Path(n).name),"Another map or shared record changed")
    (out/"cortondo-katy-court-receipt.json").write_text(json.dumps({"mapid":MID,"actors":changed,"tiles":len(additions),
       "court_requires_olive":True,"badge_scope":"Paldea QA ledger only","tm":"TM021/POUNCE",
       "engine_tested":False,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_CORTONDO_KATY_COURT_STATIC_OK",MID,len(changed),len(additions))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"): p.add_argument("--"+key,type=Path,required=True)
    d=p.parse_args()
    stage(d.base,d.archive,d.out)
