"""Connect Los Platos with Area One's north road and the south gate of Mesagoza."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from mount_approved_south_capital import SPECS
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require

TOWN=8001
AREA=8012
CITY=8002
BATTLE=(32,2)
LOW=(32,13)
UP=(31,8)
LOWER={(36,y) for y in range(21,25)}|{(35,y) for y in range(19,22)}|{(34,19),(34,18),
       (33,18),(33,17),(33,16)}|{(32,y) for y in range(13,17)}
UPPER={(31,y) for y in range(1,9)}
NEW={TOWN:{(24,0)},AREA:LOWER|UPPER,CITY:{(49,88)}}
# Each link is a paired, map-owned RPG transfer with no unchecked fallthrough.
EDGES={
 TOWN:[("Paldea: Los Platos north path [QA]",(24,1),(24,0),AREA,(36,24),8,"PaldeaOpeningNorthRoad.on_road?",True)],
 AREA:[
   ("Paldea: return to Los Platos north edge [QA]",(36,24),(36,25),TOWN,(24,1),2,"PaldeaOpeningNorthRoad.on_road?",False),
   ("Paldea: round the south Center toward the bridge [QA]",LOW,(32,12),AREA,UP,8,
     "PaldeaOpeningNorthRoad.around_center?",False),
   ("Paldea: return around the south Center [QA]",UP,(31,9),AREA,LOW,2,
     "PaldeaOpeningNorthRoad.around_center?",False),
   ("Paldea: open south gate to Mesagoza [QA]",(31,1),(31,0),CITY,(49,87),8,
     "PaldeaOpeningMesagozaGate.on_gate?",False),
 ],
 CITY:[("Paldea: return from Mesagoza to Area One [QA]",(49,87),(49,88),AREA,(31,1),2,
        "PaldeaOpeningMesagozaGate.on_gate?",True)],
}

def land(archive,mid):
    spec,=[r for r in SPECS if r[0]==mid]
    key=spec[3]
    raw=child(archive,key).read_bytes()
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    rec,=[x for x in index if any(f["file"]==key for f in x["files"])]
    img,=[f for f in rec["files"] if f["file"]==key]
    require(rec["status"]=="aprovado-visual" and sha256(raw).hexdigest()==img["sha256"],"Approved segment changed")
    with Image.open(child(archive,key)) as p:
        a=p.convert("RGB")
    for xy in NEW[mid]|{row[2] for row in EDGES[mid]}|({BATTLE} if mid==AREA else set()):
        if mid!=AREA:
            count=sum(c in {(201,173,129),(226,214,178)} for c in samples(a,xy))
        else:
            count=sum((r>=130 and 20<=r-g<=66 and 13<=g-b<=65) or
                      (g>=r+14 and g>=b+22 and 100<=r<185 and g>=139) for r,g,b in samples(a,xy))
        boundary=mid==AREA and xy in {(31,9),(36,25)}
        require(count>=(16 if boundary else 26),"Unreviewed shore or roof tile "+str((mid,xy)))

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected separate QA output")
    r=json.loads(child(base,"los-platos-center-receipt.json").read_bytes())
    require(r["mapid"]==TOWN and r["healing"] and not r["campaign_installed"] and len(r["actors"])==2,
            "Need the staged town Center")
    writes={}
    proof=[]
    rival=None
    for mid,edges in EDGES.items():
        land(archive,mid)
        name=f"Data/Map{mid}.rxdata"
        orig=child(base,name).read_bytes()
        m,(w,h),cells=read_cells(orig)
        before,_,tiles=read_cells(orig)
        rows=m.attrs["@events"]
        require(len(rows)=={TOWN:3,AREA:2,CITY:0}[mid],"Unreviewed old area events")
        for x,y in NEW[mid]:
            i=x+y*w
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,
                    "North section overwrites an existing floor")
            cells[i]=385
        walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        if mid==AREA:
            require(connected(walk,(36,24))==LOWER and connected(walk,(31,1))==UPPER and BATTLE not in walk,
                    "Northern sectors connect across a counter, water, or older town shortcut")
            p=event_page(script="PaldeaOpeningMesagozaGate.on_nemona(@event_id, get_character(0))",
                         sprite="NPC_SV_Nemona")
            p.attrs["@graphic"].attrs["@direction"]=4
            rival=actor(rows,BATTLE,b"Paldea: Nemona challenges at the Mesagoza gate [QA]",[p])
        else:
            inside=(40,36) if mid==TOWN else (49,60)
            require(edges[0][1] in connected(walk,inside),"New gate not reachable from the old area")
        for label,src,cap,dest,arrive,face,callback,touch in edges:
            require(src in walk and abs(cap[0]-src[0])+abs(cap[1]-src[1])==1
                and (cap in walk)==touch
                and any(e[3]==mid and e[1]==arrive and e[4]==src for e in EDGES[dest]),
                "Asymmetric, disconnected, or bypassable transition")
            p=event_page(warp=(dest,*arrive),touch=touch)
            cond=f"{callback}(@event_id, get_character(0))".encode()
            seq=[(111,0,[12,cond]),(201,1,[0,dest,*arrive,face,0]),(412,0,[]),(0,0,[])]
            p.attrs["@list"]=[command(*s) for s in seq]
            eid=actor(rows,cap,label.encode(),[p])
            proof.append({"from":mid,"to":dest,"event":eid,"position":cap,"arrival":arrive,"gate":callback})
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                      struct.pack(f"<{len(cells)}H",*cells))
        encoded=serialize(m,EVENT_CLASSES)
        back,_,after=read_cells(encoded)
        require(back==m and {i for i,(x,y) in enumerate(zip(tiles,after)) if x!=y}=={x+y*w for x,y in NEW[mid]}
             and all(rows[i]==e for i,e in before.attrs["@events"].items()),
                "Changed an unrelated event, floor, or earlier transfer")
        writes[name]=encoded
    shutil.copytree(base,out)
    for name,value in writes.items():
        (out/name).write_bytes(value)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
            if "Data/"+f.name not in writes),"Other regions or shared data changed")
    script=child(out,"paldea-opening-starter.rb")
    source=ROOT/"qa/paldea_campaign"
    extra="\n".join((source/v).read_text(encoding="utf-8") for v in
                    ("paldea_opening_mesagoza_gate.rb","paldea_opening_north_road.rb"))
    script.write_text(script.read_text(encoding="utf-8")+"\n"+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    (out/"mesagoza-south-gate-receipt.json").write_text(json.dumps({
        "transfers":proof,"nemona":{"mapid":AREA,"event":rival,"position":BATTLE},
        "south_center_route":"same-map fade around illustrated landmark, no traversal through its roof",
        "gate_requires_battle_result":True,"academy_open":False,"engine_tested":False,
        "campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_MESAGOZA_SOUTH_GATE_STATIC_OK","8001<->8012<->8002")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
