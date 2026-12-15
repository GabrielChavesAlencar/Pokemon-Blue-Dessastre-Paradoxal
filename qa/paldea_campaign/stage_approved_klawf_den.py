"""Bind the approved Stony Cliff chamber to its drawn mouth and guard the sandwich event."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_klawf_approach import SOURCE,ART,MID,LAND,SEALED_MOUTH
from stage_approved_opening_art import child,require

OUTSIDE=[(41,17),(41,16),(42,16),(42,15),(42,14),(42,13)]
DINING=[(12,18),(12,17),(12,16),(12,15),(12,14),(12,13),(13,13),(14,13),(14,12)]
EXIT=(12,19)
ARVEN=(14,11)

def path_is_contiguous(path):
    return all(abs(x-X)+abs(y-Y)==1 for (x,y),(X,Y) in zip(path,path[1:]))

def rocky(p):
    r,g,b=p
    return 138<=r<=224 and 33<=r-g<=51 and 24<=g-b<=63

def den_floor(p):
    r,g,b=p
    return 60<=r<=120 and 0<=r-g<=7 and 4<=g-b<=14

def add_warp(rows,tile,label,guard,to,direction):
    p=event_page(warp=(MID,*to))
    p.attrs["@list"]=[command(*row) for row in [
        (111,0,[12,guard.encode()]),(201,1,[0,MID,*to,direction,0]),(412,0,[]),(0,0,[])]]
    n=actor(rows,tile,("Paldea: "+label+" [QA]").encode(),[p])
    require(p.attrs["@trigger"]==0,"Klawf gate must be an authored action")
    return n

def stage(base,archive,out):
    base,archive=(v.resolve(strict=True) for v in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA build")
    q=json.loads(child(base,"klawf-outdoors-receipt.json").read_bytes())
    last=json.loads(child(base,"provincial-caves-and-eatery-receipt.json").read_bytes())
    pieces=[s for row in last["maps"] if row["mapid"]==MID for s in row["sectors"] if s["file"]==ART]
    require(q["mapid"]==MID and q["cave_sealed"] and not q["campaign_installed"] and
            len(pieces)==1 and not pieces[0]["portal_open"],"Unverified chamber source")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    outside,_=crop(archive,idx,SOURCE)
    inside,info=crop(archive,idx,ART)
    both=(outside.convert("RGB"),inside.convert("RGB"))
    offset=pieces[0]["offset"]
    require(info["sha256"]==pieces[0]["sha256"] and path_is_contiguous(OUTSIDE) and path_is_contiguous(DINING),
            "Source identity or painted path changed")
    # A narrow strip of passable brown rock leads up to the drawn black mouth.
    require(all(sum(rocky(c) for c in samples(both[0],p))>=32 for p in OUTSIDE[1:]) and
            sum(max(c)-min(c)<31 and c[0]<=115 for c in samples(both[0],SEALED_MOUTH))>=16 and
            all(sum(den_floor(c) for c in samples(both[1],p))>=25 for p in DINING),
            "Klawf approach no longer matches rock and the approved chamber floor")
    def inner(pos): return (offset[0]+pos[0],offset[1]+pos[1])
    trail=[inner(p) for p in DINING]
    rel=f"Data/Map{MID}.rxdata"
    raw=child(base,rel).read_bytes()
    m,(w,h),cells=read_cells(raw)
    old,_,prior=read_cells(raw)
    rows=m.attrs["@events"]
    blocked={(e.attrs["@x"],e.attrs["@y"]) for e in rows.values()}
    floor={(i%w,i//w) for i,c in enumerate(cells[:w*h]) if c==385}
    require(OUTSIDE[0] in connected(floor-blocked,LAND) and trail[0] in connected(floor,tuple(pieces[0]["anchor"])) and
            not blocked&set(OUTSIDE+trail+[SEALED_MOUTH,inner(EXIT),inner(ARVEN)]) and
            not floor&{SEALED_MOUTH,inner(EXIT),inner(ARVEN)} and not m.attrs["@encounter_list"],
            "A Klawf actor tile, mouth or existing return collided")
    candidate=floor|set(OUTSIDE+trail)
    require(OUTSIDE[-1] in connected(candidate-blocked,LAND) and trail[-1] in connected(candidate-blocked,trail[0]) and
            trail[0] not in connected(candidate-blocked,LAND),"Cave sector can leak without its event guard")
    add=set(OUTSIDE+trail)-floor
    for x,y in add:
        n=x+y*w
        require(cells[n]==384 and cells[n+w*h]==cells[n+2*w*h]==0,"New ground overwrites a source layer")
        cells[n]=385
    enter,landing,meal=OUTSIDE[-1],trail[0],trail[-1]
    gate=add_warp(rows,SEALED_MOUTH,"mouth of Klawf's den",
       f"PaldeaKlawfDen.guard?(@event_id,get_character(0),:enter,{enter[0]},{enter[1]})",landing,8)
    ret=add_warp(rows,inner(EXIT),"return from Klawf's den",
       f"PaldeaKlawfDen.guard?(@event_id,get_character(0),:leave,{landing[0]},{landing[1]})",enter,2)
    arven=actor(rows,inner(ARVEN),b"Paldea: Arven shares the Sweet Herba Mystica [QA]",[
       event_page(script=f"PaldeaKlawfDen.meal(@event_id,get_character(0),{meal[0]},{meal[1]})",sprite="trainer_PALDEA_QA_ARVEN")])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    data=serialize(m,EVENT_CLASSES)
    after,_,got=read_cells(data)
    require(after==m and all(rows[i]==v for i,v in old.attrs["@events"].items()) and
            {i for i,(a,b) in enumerate(zip(got,prior)) if a!=b}=={x+y*w for x,y in add},
            "Klawf den incorrectly changed an existing event or terrain")
    shutil.copytree(base,out)
    (out/rel).write_bytes(data)
    rb=child(out,"paldea-opening-starter.rb")
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+(ROOT/"qa/paldea_campaign/paldea_klawf_den.rb").read_text(encoding="utf-8"),
                  encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir() if "Data/"+f.name!=rel),
            "Unrelated maps or shared data changed")
    (out/"klawf-den-receipt.json").write_text(json.dumps({"mapid":MID,"actors":{"entry":gate,"return":ret,"arven":arven},
      "outside_stance":enter,"inside_stance":landing,"meal_stance":meal,"new_arts":0,
      "condition":"both titan battles","movement_dash_live":False,"engine_tested":False,"campaign_installed":False},
      indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KLAWF_DEN_STATIC_OK",MID,len(add),"guarded_no_native_dash")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"): p.add_argument("--"+k,type=Path,required=True)
    args=p.parse_args()
    stage(args.base,args.archive,args.out)
