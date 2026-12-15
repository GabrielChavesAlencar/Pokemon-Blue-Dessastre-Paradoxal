"""Link Poco, South Province Area One and Los Platos using approved dry paths."""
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
from mount_approved_south_capital import SPECS as SOUTH
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require

PATHS={
  8028:{(x,10) for x in (26,27)}|{(27,y) for y in range(1,10)}|{(26,1),(25,1),(25,0)},
  8012:{(32,48),(32,49),(35,28),(36,28)},
  8001:{(23,18),(23,19),(24,19),(25,19),(25,20),(26,20),(26,21),(27,21),
        (28,21),(29,21),(30,21),(30,22),(31,22),(31,23),(32,23),(33,23),(33,24),
        (34,24),(35,24),(35,25),(36,25),(37,25),(38,25),(38,26),(39,26),(39,27),
        (39,28),(41,28),(41,29),(41,30),(39,34),(39,35),(39,36)}|{(40,y) for y in [28,30,31,32,33,34,36,37]},
}
# source, checked standing tile, trigger, destination, standing tile, facing
EDGES={
 8028:[("Paldea: north road after lighthouse [QA]",(25,1),(25,0),8012,(32,48),8)],
 8012:[("Paldea: south road back to Poco Path [QA]",(32,48),(32,49),8028,(25,1),2),
       ("Paldea: town road to Los Platos [QA]",(35,28),(36,28),8001,(40,36),8)],
 8001:[("Paldea: Los Platos road to Area One [QA]",(40,36),(40,37),8012,(35,28),4)],
}
START={8028:(23,65),8012:(32,47),8001:(24,1)}

def artcheck(archive,mid):
    spec=next(row for row in [*SPECS,*SOUTH] if row[0]==mid)
    f=child(archive,spec[3])
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    k,=[m for m in index if any(t["file"]==spec[3] for t in m["files"])]
    q,=[t for t in k["files"] if t["file"]==spec[3]]
    require(k["status"]=="aprovado-visual" and sha256(f.read_bytes()).hexdigest()==q["sha256"],
            "Approved area art was replaced")
    with Image.open(f) as src:
        art=src.convert("RGB")
    civic={(201,173,129),(226,214,178)}
    for xy in PATHS[mid]:
        p=samples(art,xy)
        if mid==8001:
            const_center=art.getpixel((xy[0]*32+16,xy[1]*32+16))
            verge=xy in {(41,28),(39,34)} and const_center==(129,126,101)
            lamp_edge=xy==(36,25) and const_center==(236,222,161)
            require(sum(c in civic for c in p)>=(16 if verge else 19) and (const_center in civic or verge or lamp_edge),
                    "Los Platos crossing a roof, fountain or lawn at "+str(xy))
        else:
            # Paths, concrete beside the lighthouse and dry meadow at the Area One transition.
            road=sum((r>=145 and 25<=r-g<=68 and 21<=g-b<=58) or
                     (145<=r<=208 and abs(r-g)<=12 and 10<=g-b<=35) or
                     (g>=r+14 and g>=b+24 and r>=100 and g>=140) for r,g,b in p)
            require(road>=21,"Transition is not on a reviewed dry tile: "+str((mid,xy)))

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected new QA output")
    rc=json.loads(child(base,"lighthouse-story-receipt.json").read_bytes())
    require(rc["mapid"]==8028 and not rc["province_open"] and not rc["farol_lab_open"] and
            not rc["campaign_installed"],"Need the guarded lighthouse QA build")
    writes={}
    proof=[]
    for mid,edges in EDGES.items():
        artcheck(archive,mid)
        path=f"Data/Map{mid}.rxdata"
        old=child(base,path).read_bytes()
        m,(w,h),cells=read_cells(old)
        saved,_,was=read_cells(old)
        rows=m.attrs["@events"]
        require(len(rows)==(12 if mid==8028 else 0),"Unexpected area occupant")
        changed=set()
        for x,y in PATHS[mid]:
            i=x+y*w
            require(cells[i] in (384,385) and cells[i+w*h]==cells[i+2*w*h]==0,"Unreviewed overlay in path")
            if cells[i]==384:
                cells[i]=385
                changed.add(i)
        floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        footprints=connected(floor,START[mid])
        if mid==8028:
            require((24,2) not in footprints and (24,7) not in footprints and (24,1) not in footprints,
                    "Upper lookout or lighthouse lab bypassed")
        for role,approach,cap,to,arrival,face in edges:
            x,y=cap
            require(approach in footprints and cap in footprints and abs(x-approach[0])+abs(y-approach[1])==1
                 and sum(p in floor for p in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)])==1,
                 "Transfer step has an alternate escape or is disconnected")
            require(any(back[3]==mid and back[1]==arrival and back[4]==approach for back in EDGES[to]),
                    "Asymmetric road")
            pg=event_page(warp=(to,*arrival),touch=True)
            seq=[(111,0,[12,b"PaldeaOpeningSouthRoad.on_gate?(@event_id, get_character(0))"]),
                 (201,1,[0,to,*arrival,face,0]),(412,0,[]),(0,0,[])]
            pg.attrs["@list"]=[command(*a) for a in seq]
            eid=actor(rows,cap,role.encode(),[pg])
            proof.append({"from":mid,"to":to,"event":eid,"cap":cap,"spawn":arrival})
        require(all(i in rows for i in saved.attrs["@events"]),"Earlier story removed")
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                          struct.pack(f"<{len(cells)}H",*cells))
        raw=serialize(m,EVENT_CLASSES)
        back,_,final=read_cells(raw)
        require(back==m and all(rows[i]==e for i,e in saved.attrs["@events"].items()) and
             {i for i,(a,b) in enumerate(zip(was,final)) if a!=b}==changed,"Prior MapID data changed")
        writes[path]=raw
    shutil.copytree(base,out)
    for name,raw in writes.items():
        (out/name).write_bytes(raw)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
           if "Data/"+f.name not in writes),"Shared data or another region changed")
    script=child(out,"paldea-opening-starter.rb")
    script.write_text(script.read_text(encoding="utf-8")+"\n"+
        (ROOT/"qa/paldea_campaign/paldea_opening_south_road.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    (out/"lighthouse-los-platos-road-receipt.json").write_text(json.dumps({
        "gates":proof,"after_lookout":True,"los_platos_services":False,"mesagoza_gate_open":False,
        "engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_LIGHTHOUSE_LOS_PLATOS_ROAD_STATIC_OK","8028<->8012<->8001")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
