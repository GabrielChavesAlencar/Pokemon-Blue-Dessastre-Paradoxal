"""Compose proven QA transfers without overwriting either Map8000 overlay."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct

from connect_approved_poco_seam import read_cells
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, loads, serialize, table
from paldea_poco_seam import can_step
from build_johto_events import EVENT_CLASSES
from stage_approved_opening_art import child, require

CABO,HOME,POCO=8000,8027,8028
HOPS={
    CABO: {(14,15):(HOME,51,16,8), (32,0):(POCO,23,65,8)},
    HOME: {(51,17):(CABO,14,16,2)},
    POCO: {(23,66):(CABO,32,1,2)},
}
DELTAS={(14,15),(14,16),(14,17),(32,0)}

def retained(a,b):
    return {k:v for k,v in a.attrs.items() if k not in ("@data","@events")}=={
            k:v for k,v in b.attrs.items() if k not in ("@data","@events")}

def read(root,mid):
    return child(root,f"Data/Map{mid}.rxdata").read_bytes()

def unpack_event(ev):
    e=ev.attrs
    page,=e["@pages"]
    p=page.attrs
    require(p["@trigger"]==1 and p["@through"] and
            all(not p["@condition"].attrs[k] for k in (
                "@switch1_valid","@switch2_valid","@variable_valid","@self_switch_valid")),
            "QA transfer is no longer a simple Player Touch")
    cmd,tail=p["@list"]
    op,params=cmd.attrs["@code"],cmd.attrs["@parameters"]
    require(op==201 and len(params)==6 and params[0]==params[-1]==0 and
            tail.attrs["@code"]==0 and tail.attrs["@parameters"]==[],"Unexpected transfer command")
    return (e["@x"],e["@y"]),tuple(params[1:5])

def merge_cabo(before,door,seam):
    s,shape,base=read_cells(before)
    w,h=shape
    require(not s.attrs["@events"] and shape==(72,36),"Starting Cabo has unreviewed geometry")
    changed=set()
    result=list(base)
    events={}
    for raw in (door,seam):
        obj,dims,cells=read_cells(raw)
        require(dims==shape and retained(s,obj),"Isolated overlay changed protected Cabo metadata")
        delta={i for i,(a,b) in enumerate(zip(base,cells)) if a!=b}
        require(delta and not delta&changed and all(i<w*h and base[i]==384 and cells[i]==385 for i in delta),
                "Conflicting overlay or extra terrain")
        changed.update(delta)
        for i in delta:
            result[i]=cells[i]
        e,=obj.attrs["@events"].values()
        e=deepcopy(e)
        location,transfer=unpack_event(e)
        require(HOPS[CABO].get(location)==transfer and all(unpack_event(v)[0]!=location for v in events.values()),
                "Unexpected or duplicate Cabo transfer")
        i=len(events)+1
        e.attrs["@id"]=i
        events[i]=e
    require(changed=={x+y*w for x,y in DELTAS} and len(events)==2,"Required Cabo terrain/event incomplete")
    road={(i%w,i//w) for i,v in enumerate(result[:w*h]) if v==385}
    require((32,1) not in connected(road,(14,16)),"Unproved road bypasses prologue")
    s.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(result))+
           struct.pack(f"<{len(result)}H",*result))
    s.attrs["@events"]=events
    raw=serialize(s,EVENT_CLASSES)
    require(read_cells(raw)[0]==s,"Merged map or event IDs did not round-trip")
    return raw

def prepare(base,home,poco,out):
    base,home,poco=(v.resolve(strict=True) for v in (base,home,poco))
    require(not out.exists() and all(not out.resolve().is_relative_to(v) for v in (base,home,poco)),
            "Must compose outside all QA inputs")
    door=json.loads(child(home,"home-door-receipt.json").read_bytes())
    seam=json.loads(child(poco,"seam-receipt.json").read_bytes())
    require(not door["campaign_activated"] and not door["stairs_linked"] and
            not seam["campaign_activation"] and seam["scope"]=="isolated-fixture",
            "Not the sealed opening transfer fixtures")
    writes={
        CABO:merge_cabo(read(base,CABO),read(home,CABO),read(poco,CABO)),
        HOME:read(home,HOME),POCO:read(poco,POCO)
    }
    states={i:read_cells(raw) for i,raw in writes.items()}
    ts=loads(child(base,"Data/Tilesets.rxdata").read_bytes())
    for i,(m,shape,cells) in states.items():
        require(retained(read_cells(read(base,i))[0],m),"Changed unplanned metadata")
        events=m.attrs["@events"]
        require(len(events)==len(HOPS[i]),"Lost or duplicated event")
        passage=table(ts[m.attrs["@tileset_id"]].attrs["@passages"],1,386,1,1)
        for eventid,e in events.items():
            require(e.attrs["@id"]==eventid,"Collision in event IDs")
            at,hop=unpack_event(e)
            require(HOPS[i].get(at)==hop,"Wrong landing coordinates")
            dest,x,y,face=hop
            _,(dw,dh),dcells=states[dest]
            require(0<=x<dw and 0<=y<dh and dcells[x+y*dw]==385 and (x,y) not in HOPS[dest],
                    "Landing blocked or retriggers on coming back")
            dx,dy={2:(0,1),8:(0,-1)}[face]
            require(can_step(cells,shape,passage,(at[0]-dx,at[1]-dy),face),"Cannot reach the trigger physically")
    shutil.copytree(base,out)
    for mid,raw in writes.items():
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    for f in (base/"Data").iterdir():
        if f.name not in {f"Map{i}.rxdata" for i in writes}:
            require(f.read_bytes()==(out/"Data"/f.name).read_bytes(),"Unexpected shared or unrelated change")
    (out/"opening-transfers-receipt.json").write_text(json.dumps({
        "mapids":sorted(writes),"reciprocal_pairs":2,"event_count":4,"split_cabo_components":True,
        "stairs_linked":False,"story_gates_live":False,"engine_tested":False,"campaign_installed":False,
        "sha256":{mid:sha256(raw).hexdigest() for mid,raw in writes.items()}},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_OPENING_TRANSFER_COMPOSITION_STATIC_OK", "8000/8027/8028", "4 events")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","home","poco","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.home,a.poco,a.out)
