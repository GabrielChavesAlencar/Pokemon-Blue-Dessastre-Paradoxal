"""Prove the lower plaza's east and west public approaches without releasing gates."""
import argparse
from collections import deque
import json
from pathlib import Path
import shutil
import struct

from compose_approved_opening_transfers import read_cells
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from mount_approved_south_capital import CIVIC
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES
from stage_approved_mesagoza_staircase import MAP,ART,PAVING
from stage_approved_opening_art import child,require

START=(49,60)
APPROACHES={"west":((1,50),(0,50)),"east":((98,46),(99,46))}
DIRECTIONS=((1,0),(-1,0),(0,1),(0,-1))

def shortest(cells,source,dest):
    require(source in cells and dest in cells,"Candidate gate or plaza obstructed")
    parents={source:None}
    work=deque([source])
    while work:
        n=work.popleft()
        if n==dest:
            route=[]
            while n is not None:
                route.append(n)
                n=parents[n]
            return route[::-1]
        for dx,dy in DIRECTIONS:
            p=n[0]+dx,n[1]+dy
            if p in cells and p not in parents:
                parents[p]=n
                work.append(p)
    raise ValueError("Approved plaza road is disconnected")

def prepare(base,archive,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    prior=json.loads(child(base,"treasure-hunt-receipt.json").read_bytes())
    require(prior["opening_invitations_mounted"] and not prior["provincial_gates_open"] and
            not prior["campaign_installed"],"Requires sealed Academy briefing")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    art,meta=crop(archive,idx,ART)
    art=art.convert("RGB")
    f=f"Data/Map{MAP}.rxdata"
    original=child(base,f).read_bytes()
    m,(w,h),data=read_cells(original)
    require((w,h)==tuple(meta["tiles"])==(100,89),"Unexpected Mesagoza canvas")
    events={(v.attrs["@x"],v.attrs["@y"]) for v in m.attrs["@events"].values()}
    floor={(i%w,i//w) for i,v in enumerate(data[:w*h]) if v==385}
    roads={(x,y) for x in range(1,w-1) for y in range(43,70)
           if sum(art.getpixel((x*32+i,y*32+j)) in PAVING|CIVIC
                  for i in range(6,27,4) for j in range(6,27,4))>=27}
    additions=set()
    rows={}
    lower_existing={(x,y) for x,y in floor if 43<=y<70}
    for side,(stance,edge) in APPROACHES.items():
        steps=shortest((roads|lower_existing)-events,START,stance)
        require(50<=len(steps)<=75 and edge not in floor and edge not in events and
                all(0<x<99 and 43<=y<70 for x,y in steps),"Approach would open an unrelated route")
        require(sum(art.getpixel((edge[0]*32+i,edge[1]*32+j)) in CIVIC
                    for i in range(6,27,4) for j in range(6,27,4))>=27,"Edge is not authored public road")
        additions.update(set(steps)-floor)
        rows[side]={"approach":stance,"sealed_edge":edge,"witness_steps":len(steps)-1}
    lower=connected((floor|additions)-events,START)
    require(START in connected(floor-events,(49,87)) and all(pos[0] in lower for pos in APPROACHES.values()) and
            not lower&{(49,42),(49,41),(49,40),(49,25),(59,27)},"A stair or schoolyard was bypassed")
    for x,y in additions:
        i=x+y*w
        require(data[i]==384 and data[i+w*h]==data[i+2*w*h]==0,"Overwriting authored layer")
        data[i]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(data))+
                             struct.pack(f"<{len(data)}H",*data))
    built=serialize(m,EVENT_CLASSES)
    actual,_,reloaded=read_cells(built)
    before,_,old=read_cells(original)
    require(actual==m and actual.attrs["@events"]==before.attrs["@events"] and
            {i for i,(p,q) in enumerate(zip(old,reloaded)) if p!=q}=={x+y*w for x,y in additions},
            "Existing Mesagoza events or terrain changed")
    shutil.copytree(base,out)
    (out/f).write_bytes(built)
    (out/"provincial-approaches-receipt.json").write_text(json.dumps({"mapid":MAP,"links":rows,
         "tiles_added":len(additions),"new_approved_arts_mounted":0,"portals":0,"campaign_installed":False},
         indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_PROVINCIAL_APPROACHES_STATIC_OK",len(additions),"gates_still_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.archive,a.out)
