"""Bind the scripted rescue to the approved upper exit and a one-way road drop."""
import argparse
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
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_grotto_story import PHASES
from stage_approved_opening_art import child,require

POCO=8028
CAVE=8029
ARRIVAL=(35,19)
ACTOR=(35,20)
DROP=(33,19)
ROAD=(32,19)
PORTION={(35,19),(34,19)}
SPRITE="NPC_SV_Nemona"

def conditional(method,dest,face):
    test=f"PaldeaOpeningLedge.{method}(@event_id, get_character(0))".encode()
    return [(111,0,[12,test]),(201,1,[0,*dest,face,0]),(412,0,[]),(0,0,[])]

def encode(c,sequence):
    c.attrs["@list"]=[command(*a) for a in sequence]

def assert_encoded(p,sequence):
    require([(v.attrs["@code"],v.attrs["@indent"],v.attrs["@parameters"]) for v in p.attrs["@list"]]==sequence,
            "Transfer lost its condition")

def stage(base,archive,out):
    base,archive=(x.resolve(strict=True) for x in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh QA output")
    receipt=json.loads(child(base,"grotto-story-receipt.json").read_bytes())
    require(receipt["mapid"]==CAVE and not receipt["upper_exit_open"] and
            len(receipt["phases"])==4 and not receipt["campaign_installed"],"Want the sealed rescue scene")
    _,_,_,path,hash_,*_=next(v for v in SPECS if v[0]==POCO)
    f=child(archive,path)
    require(sha256(f.read_bytes()).hexdigest()==hash_,"Approved Poco Path art differs")
    with Image.open(f) as src:
        im=src.convert("RGB")
    def dirt(p):
        return sum(r>=156 and 20<=r-g<=50 and 28<=g-b<=69 for r,g,b in samples(im,p))
    require(all(dirt(xy)>=27 for xy in PORTION|{ACTOR,DROP,ROAD}),"Upper handoff is not on the drawn dry trail")

    p_path=f"Data/Map{POCO}.rxdata"
    before=child(base,p_path).read_bytes()
    p,(w,h),cells=read_cells(before)
    old_p,_,old_cells=read_cells(before)
    ev=p.attrs["@events"]
    require((w,h)==(52,67) and len(ev)==6,"Wrong descent fixture")
    for x,y in PORTION:
        i=x+y*w
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Upper ledge overrides an existing route")
        cells[i]=385
    floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require(connected(floor,ARRIVAL)==PORTION and ROAD in connected(floor,(23,65))
            and ACTOR not in floor and DROP not in floor,"Upper ledge can be reached from below or misses the road")
    nemona=event_page(script="PaldeaOpeningLedge.on_nemona(@event_id, get_character(0))",sprite=SPRITE)
    nemona.attrs["@graphic"].attrs["@direction"]=8
    nid=actor(ev,ACTOR,b"Paldea: Nemona at upper grotto ledge [QA]",[nemona])
    drop=event_page(warp=(POCO,*ROAD))
    dp_seq=conditional("drop?",(POCO,*ROAD),4)
    encode(drop,dp_seq)
    did=actor(ev,DROP,b"Paldea: one-way drop to lighthouse road [QA]",[drop])
    p.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                          struct.pack(f"<{len(cells)}H",*cells))
    p_bytes=serialize(p,EVENT_CLASSES)
    b,_,b_cells=read_cells(p_bytes)
    require(b==p and all(ev[i]==e for i,e in old_p.attrs["@events"].items()) and
            {i for i,(x,y) in enumerate(zip(old_cells,b_cells)) if x!=y}=={x+y*w for x,y in PORTION},
            "Unrelated Poco Path data changed")
    assert_encoded(b.attrs["@events"][did].attrs["@pages"][0],dp_seq)

    c_path=f"Data/Map{CAVE}.rxdata"
    c_base=child(base,c_path).read_bytes()
    c,_,c_tiles=read_cells(c_base)
    c_orig,_,_=read_cells(c_base)
    cr=c.attrs["@events"]
    rescue_id=receipt["phases"][-1]["event"]
    loc,_,name,_=PHASES[-1]
    rr=cr[rescue_id]
    require((rr.attrs["@x"],rr.attrs["@y"])==loc and rr.attrs["@name"]==name.encode() and
            len(rr.attrs["@pages"])==2,"Wrong owner at the rescue boundary")
    sc_seq=conditional("rescue_exit?",(POCO,*ARRIVAL),2)
    encode(rr.attrs["@pages"][0],sc_seq)
    c_bytes=serialize(c,EVENT_CLASSES)
    state,_,c_new=read_cells(c_bytes)
    require(state==c and c_new==c_tiles and all(cr[k]==v for k,v in c_orig.attrs["@events"].items() if k!=rescue_id)
            and not cr[rescue_id].attrs["@pages"][0].attrs["@through"],"Other cave scene or floor changed")
    assert_encoded(state.attrs["@events"][rescue_id].attrs["@pages"][0],sc_seq)

    shutil.copytree(base,out)
    (out/p_path).write_bytes(p_bytes)
    (out/c_path).write_bytes(c_bytes)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name not in (c_path,p_path)),"Shared or unrelated data changed")
    script=child(out,"paldea-opening-starter.rb")
    script.write_text(script.read_text(encoding="utf-8")+"\n"+
        (ROOT/"qa/paldea_campaign/paldea_opening_ledge.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    (out/"upper-ledge-receipt.json").write_text(json.dumps({
        "grotto_rescue":[CAVE,rescue_id],"arrival":[POCO,*ARRIVAL],
        "nemona":nid,"tm":"TM032:SWIFT","drop":did,"lighthouse_road":[POCO,*ROAD],
        "grotto_upper_return_open":False,"lighthouse_battle_open":False,
        "engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_UPPER_LEDGE_STATIC_OK","8029->8028","TM032_SWIFT")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
