"""Stage first Arven duel and a same-map ladder on the approved lighthouse art."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,SPECS
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page
from draw_paldea_arven_qa import generate
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require

MAP=8028
TYPE="PALDEA_QA_ARVEN"
LOWER=(24,8)
UP=(24,7)
UPPER=(24,2)
DOWN=(23,2)
NEMONA=(24,1)
ARVEN=(25,9)
APPROACH=(25,10)
PATIO={(x,y) for x in range(22,26) for y in range(8,11)}

def trans(rows,spot,title,method,arrive,facing):
    p=event_page(warp=(MAP,*arrive))
    condition=f"PaldeaOpeningLighthouse.{method}(@event_id, get_character(0))".encode()
    seq=[(111,0,[12,condition]),(201,1,[0,MAP,*arrive,facing,0]),(412,0,[]),(0,0,[])]
    p.attrs["@list"]=[command(*r) for r in seq]
    return actor(rows,spot,title.encode(),[p]),seq

def paint_check(char,battle):
    with Image.open(char) as p:
        require(p.mode=="RGBA" and p.size==(96,128),"Arven charset grid is not 4 x 4")
        boxes=[p.crop((x*24,y*32,(x+1)*24,(y+1)*32)) for x in range(4) for y in range(4)]
        require(all(f.getpixel((0,0))[3]==0 and f.getbbox() and 120<=sum(a>0 for *_,a in f.getdata())<=450
                    for f in boxes) and len({f.tobytes() for f in boxes})>=10,
                "Arven charset has missing or duplicate orientations")
    with Image.open(battle) as p:
        require(p.mode=="RGBA" and p.size==(112,144) and p.getpixel((0,0))[3]==0 and p.getbbox(),
                "Arven battle portrait lost transparency or sizing")

def stage(base,archive,out):
    base,archive=(x.resolve(strict=True) for x in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected a fresh QA staging area")
    prior=json.loads(child(base,"treasure-south-receipt.json").read_bytes())
    require({r["mapid"] for r in prior["maps"]}=={8003,8013,8014} and not prior["campaign_installed"],
            "Expected the unpublished south fixture")
    r=json.loads(child(base,"upper-ledge-receipt.json").read_bytes())
    require(r["lighthouse_road"][0]==MAP and not r["lighthouse_battle_open"],"Wrong upper ledge fixture")
    spec,=[v for v in SPECS if v[0]==MAP]
    art=child(archive,spec[3])
    require(sha256(art.read_bytes()).hexdigest()==spec[4],"Approved lighthouse raster changed")
    with Image.open(art) as p:
        im=p.convert("RGB")
    def slab(xy):
        return sum(140<=red<=210 and abs(red-green)<=14 and 9<=green-blue<=40
                   for red,green,blue in samples(im,xy))
    def stair(xy):
        return sum(105<=red<=195 and abs(red-green)<=15 and abs(green-blue)<=21
                   for red,green,blue in samples(im,xy))
    require(all(slab(xy)>=29 for xy in PATIO) and all(stair(xy)>=22 for xy in [UPPER,DOWN,NEMONA]),
            "Lighthouse actors do not line up with the approved front yard or upper landing")
    name=f"Data/Map{MAP}.rxdata"
    old=child(base,name).read_bytes()
    m,(w,h),cells=read_cells(old)
    original,_,prev=read_cells(old)
    ev=m.attrs["@events"]
    require((w,h)==(52,67) and len(ev)==8 and r["nemona"] in ev and r["drop"] in ev,
            "Wrong Poco Path build or event collision")
    # The two landings are detached; the facade and all boundary cells are still solid.
    new=PATIO|{UPPER}
    for x,y in new:
        index=x+y*w
        require(cells[index]==384 and cells[index+w*h]==cells[index+2*w*h]==0,"Lighthouse overlaps old geometry")
        cells[index]=385
    walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require({LOWER,APPROACH}<=connected(walk-{ARVEN},(23,65)) and connected(walk,UPPER)=={UPPER}
            and {UP,DOWN,NEMONA}.isdisjoint(walk),"Facade or park geometry creates a bypass")
    arven=event_page(script="PaldeaOpeningLighthouse.on_arven(@event_id, get_character(0))",sprite=f"trainer_{TYPE}")
    nemona=event_page(script="PaldeaOpeningLighthouse.on_nemona(@event_id, get_character(0))",sprite="NPC_SV_Nemona")
    arv_id=actor(ev,ARVEN,b"Paldea: Arven at lighthouse facade [QA]",[arven])
    nem_id=actor(ev,NEMONA,b"Paldea: Nemona lighthouse lookout [QA]",[nemona])
    climb=trans(ev,UP,"Paldea: ladder up to lighthouse lookout [QA]","climb_up?",UPPER,8)
    down=trans(ev,DOWN,"Paldea: ladder down from lighthouse lookout [QA]","climb_down?",LOWER,2)
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                           struct.pack(f"<{len(cells)}H",*cells))
    raw=serialize(m,EVENT_CLASSES)
    parsed,_,actual=read_cells(raw)
    require(parsed==m and all(ev[i]==v for i,v in original.attrs["@events"].items())
         and {i for i,(a,b) in enumerate(zip(prev,actual)) if a!=b}=={y*w+x for x,y in new},
         "Unrelated Poco Path data or older actor changed")
    for eid,expected in [climb,down]:
        pg=parsed.attrs["@events"][eid].attrs["@pages"][0].attrs
        require([(i.attrs["@code"],i.attrs["@indent"],i.attrs["@parameters"]) for i in pg["@list"]]==expected
             and pg["@trigger"]==0 and not pg["@through"],"Ladder lost its Arven gate")
    shutil.copytree(base,out)
    (out/name).write_bytes(raw)
    front=out/"Graphics"/"Trainers"/f"{TYPE}.png"
    char=out/"Graphics"/"Characters"/f"trainer_{TYPE}.png"
    require(not front.exists() and not char.exists(),"Arven artwork alias collision")
    generate(char,front)
    paint_check(char,front)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name!=name),"Existing region data changed")
    script=child(out,"paldea-opening-starter.rb")
    src=ROOT/"qa/paldea_campaign"
    script.write_text(script.read_text(encoding="utf-8")+"\n" + "\n".join(
        (src/key).read_text(encoding="utf-8") for key in ["paldea_opening_arven.rb","paldea_opening_lighthouse.rb"]),
        encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    (out/"lighthouse-story-receipt.json").write_text(json.dumps({
        "mapid":MAP,"arven":arv_id,"nemona":nem_id,"lower":LOWER,"upper":UPPER,"ladder":[climb[0],down[0]],
        "field_art":"original pixel QA","portrait_sha256":sha256(front.read_bytes()).hexdigest(),
        "charset_sha256":sha256(char.read_bytes()).hexdigest(),"farol_lab_open":False,
        "province_open":False,"engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_LIGHTHOUSE_STORY_STATIC_OK",MAP,"arven_then_lookout","lab_closed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
