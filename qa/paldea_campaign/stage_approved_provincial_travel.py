"""Program guarded transfers between approved provincial road approaches."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require
from stage_approved_provincial_approaches import shortest

PROVINCES=[
 (8013,"exteriores/14-paldea-south-area-2/mapa.png",(43,64,28,37),(47,36),(64,30),(65,30),
  {(198,171,114),(145,125,88),(181,155,104),(197,166,119)},True),
 (8014,"exteriores/15-paldea-south-area-3/mapa.png",(3,19,22,27),(6,26),(3,25),(2,25),
  {(203,176,132),(145,125,88),(181,155,104)},False),
]
GATES=[
 ("west",8002,(1,50),(0,50),8013,(64,30),4,"west road from Mesagoza"),
 ("east",8002,(98,46),(99,46),8014,(3,25),6,"east road from Mesagoza"),
 ("west_return",8013,(64,30),(65,30),8002,(1,50),6,"return from South Province Area Two"),
 ("east_return",8014,(3,25),(2,25),8002,(98,46),4,"return from South Province Area Three"),
]

def stage(base,archive,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    entry=json.loads(child(base,"provincial-approaches-receipt.json").read_bytes())
    require(entry["mapid"]==8002 and entry["portals"]==0 and not entry["campaign_installed"],
            "Approved city approaches not found")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    content={}
    changed={}
    for mid in (8002,8013,8014):
        path=f"Data/Map{mid}.rxdata"
        m,(w,h),cells=read_cells(child(base,path).read_bytes())
        require(not m.attrs["@encounter_list"],"Existing encounters must be preserved")
        content[mid]=(m,w,h,cells,path)
        changed[mid]=set()
    floor=lambda mid: {(i%content[mid][1],i//content[mid][1]) for i,v in enumerate(
        content[mid][3][:content[mid][1]*content[mid][2]]) if v==385}
    for mid,art,(left,right,top,bottom),start,stance,edge,palette,packed_earth in PROVINCES:
        m,w,h,cells,_=content[mid]
        approved,spec=crop(archive,idx,art)
        im=approved.convert("RGB")
        sw,sh=spec["tiles"]
        require(sw<=w and sh<=h and 0<=left<=right<sw and 0<=top<=bottom<sh,
                "Original provincial ground no longer fits its canvas")
        def dry(rgb):
            r,g,b=rgb
            return rgb in palette or (packed_earth and 167<=r<=210 and 34<=r-g<=43 and 32<=g-b<=47)
        candidate={(x,y) for x in range(left,right+1) for y in range(top,bottom+1)
                   if sum(dry(im.getpixel((x*32+i,y*32+j))) for i in range(6,27,4)
                          for j in range(6,27,4))>=27}
        before=floor(mid)
        require(start in before and not m.attrs["@events"],"Existing provincial trail or events changed")
        walkway=shortest((before|candidate)-{edge},start,stance)
        additions=set(walkway)-before
        require(len(additions)<=35 and all(0<x<w-1 and 0<y<h-1 for x,y in walkway),
                "Provincial approach extends past the reviewed road")
        for x,y in additions:
            k=x+y*w
            require(cells[k]==384 and cells[k+w*h]==cells[k+2*w*h]==0,"Overwriting map data")
            cells[k]=385
            changed[mid].add(k)
        require(stance in connected(floor(mid),start) and edge not in floor(mid),"Return blocked or water passable")
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                                 struct.pack(f"<{len(cells)}H",*cells))
    proof=[]
    for side,mid,stance,edge,dest,landing,direction,label in GATES:
        m,_,_,_,_=content[mid]
        if mid==8002:
            row=entry["links"][side]
            require(tuple(row["approach"])==stance and tuple(row["sealed_edge"])==edge,
                    "City gate moved")
        require(stance in floor(mid) and landing in floor(dest) and edge not in floor(mid) and
                abs(stance[0]-edge[0])+abs(stance[1]-edge[1])==1,"Unsafe provincial transfer")
        check=f"PaldeaProvincialTravel.on_gate?(@event_id, get_character(0), :{side})".encode()
        p=event_page(warp=(dest,*landing))
        p.attrs["@list"]=[command(*z) for z in [
            (111,0,[12,check]),(201,1,[0,dest,*landing,direction,0]),(412,0,[]),(0,0,[])]]
        n=actor(m.attrs["@events"],edge,("Paldea: "+label+" [QA]").encode(),[p])
        require(p.attrs["@trigger"]==0,"Transfer must require intentional interaction")
        proof.append({"side":side,"from_map":mid,"from_stance":stance,"event":n,
                      "to_map":dest,"arrival":landing,"requires":"treasure_hunt_briefed"})
    shutil.copytree(base,out)
    for mid,(m,_,_,_,f) in content.items():
        pre,_,original=read_cells(child(base,f).read_bytes())
        built=serialize(m,EVENT_CLASSES)
        parsed,_,data=read_cells(built)
        require(parsed==m and all(parsed.attrs["@events"][k]==v for k,v in pre.attrs["@events"].items()) and
                {i for i,(x,y) in enumerate(zip(original,data)) if x!=y}==changed[mid],
                "An existing story event or tile was altered")
        (out/f).write_bytes(built)
    src=ROOT/"qa/paldea_campaign/paldea_provincial_travel.rb"
    shared=child(out,"paldea-opening-starter.rb")
    shared.write_text(shared.read_text(encoding="utf-8")+"\n"+src.read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(shared)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name not in {m[4] for m in content.values()}),"Unrelated game data changed")
    (out/"provincial-travel-receipt.json").write_text(json.dumps({"transfers":proof,"new_approved_arts_mounted":0,
        "story_guard":"briefed","engine_tested":False,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_PROVINCIAL_TRAVEL_STATIC_OK",len(proof),"requires_treasure_hunt_briefing")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
