"""A04d: six exact scratch-only Player Touch transfers, no caller in the game."""
from collections import deque
from copy import deepcopy
import hashlib
import struct

import paldea_a04_closed_handoff as closed
import paldea_poco_seam as engine
from paldea_cabo_poco import RubyData, anchor_pallet, loads, need, serialize

MARKER="MAPID_PALDEA_A04_THREE_RECIPROCAL_SCRATCH_PAIRS_OK"
NATIVE=(47318221746,144990646784,"c7ff438882b6e146ebedbaa15b00b6d449259bd1",
        "MAPID_PALDEA_A04_AREA_ONE_LOS_PLATOS_6_NATIVE_CAPS_OK")
FROZEN=(
    ("southern_town_entry", (28,30),(28,29),(15,28),(15,29),"lower"),
    ("west_road", (16,27),(16,28),(1,15),(0,15),"upper"),
    ("north_road", (36,27),(36,28),(21,1),(21,0),"upper"),
)
INDEX=closed.INDEX
IDS=closed.IDS
CAP_TILE=1668
OPPOSITE={2:8,4:6,6:4,8:2}


def direction(entry,cap):
    moves=[d for d,(dx,dy,*_) in engine.MASK.items() if (dx,dy)==(cap[0]-entry[0],cap[1]-entry[1])]
    need(len(moves)==1,"nonadjacent approach")
    return moves[0]


def plan(receipt):
    need(receipt["marker"]==closed.MARKER and receipt["transfers_activated"]==0 and
         receipt["write_files"]==0 and receipt["direct_mesagoza_warp"] is False,
         "only sealed handoff inputs are allowed")
    exact=[]
    for role,ae,ac,te,tc,zone in FROZEN:
        exact.append(dict(role=role,state="closed",area_one=dict(id=8012,zone=zone,approach=list(ae),cap=list(ac)),
                          los_platos=dict(id=8001,approach=list(te),cap=list(tc))))
    need(receipt["paired_caps"]==exact,"the three natively audited endpoint pairs changed")
    result=[]
    for i,row in enumerate(exact,1):
        for kind,other in (("area_one","los_platos"),("los_platos","area_one")):
            here,dest=row[kind],row[other]
            result.append(dict(event_id=i,role=row["role"],source=here["id"],approach=here["approach"],
                             cap=here["cap"],direction=direction(here["approach"],here["cap"]),
                             destination=dest["id"],arrival=dest["approach"],
                             arrive_facing=OPPOSITE[direction(dest["approach"],dest["cap"])]))
    return result


def flood(cells,shape,passage,seed):
    queue=deque([tuple(seed)])
    seen={tuple(seed)}
    while queue:
        x,y=queue.popleft()
        for d,(dx,dy,*_) in engine.MASK.items():
            near=x+dx,y+dy
            if near not in seen and engine.can_step(cells,shape,passage,(x,y),d):
                seen.add(near)
                queue.append(near)
    return seen


def event(edge):
    dst=edge["destination"]
    x,y=edge["arrival"]
    page=engine.event_page(warp=(dst,x,y),touch=True)
    page.attrs["@list"][0].attrs["@parameters"]=[0,dst,x,y,edge["arrive_facing"],0]
    ident=edge["event_id"]
    x,y=edge["cap"]
    return engine.ruby("RPG::Event",id=ident,name=("QA Paldea A04d "+edge["role"]).encode("ascii"),
                       x=x,y=y,pages=[page])


def verify_event(ev,edge):
    k=ev.attrs
    need(k["@id"]==edge["event_id"] and [k["@x"],k["@y"]]==edge["cap"] and len(k["@pages"])==1,
         "bad entrance coordinates or page count")
    p=k["@pages"][0].attrs
    flags=p["@condition"].attrs
    need(p["@trigger"]==1 and p["@through"] and not any(flags[key] for key in
         ("@switch1_valid","@switch2_valid","@variable_valid","@self_switch_valid")),"active gameplay condition")
    g=p["@graphic"].attrs
    need(g["@tile_id"]==0 and not g["@character_name"],"unexpected new sprite or tile")
    x,y=edge["arrival"]
    need([(e.attrs["@code"],e.attrs["@parameters"]) for e in p["@list"]]==
         [(201,[0,edge["destination"],x,y,edge["arrive_facing"],0]),(0,[])],"unexpected action besides direct travel")


def overlay(raw,edges,passage,unused_caps):
    m,shape,before=engine.unpack_map(raw)
    need(not m.attrs["@events"] and not m.attrs["@encounter_list"],"source isn't event-free")
    baseline=deepcopy(m.attrs)
    w,h=shape
    new=list(before)
    changed=[]
    for edge in edges:
        cx,cy=edge["cap"]
        j=engine.point(shape,cx,cy)
        i=j+w*h
        need(new[i]==CAP_TILE and new[j] and passage[new[j]]&15==0 and not new[i+w*h] and
             not engine.can_step(before,shape,passage,edge["approach"],edge["direction"]),"noncanonical locked cap")
        new[i]=0
        changed.append(i)
    need(len(set(changed))==3,"overlapping caps")
    for edge in edges:
        cx,cy=edge["cap"]
        touching=[]
        for d,(dx,dy,*_) in engine.MASK.items():
            x,y=cx-dx,cy-dy
            if 0<=x<w and 0<=y<h and engine.can_step(new,shape,passage,(x,y),d):
                touching.append([x,y])
        need(touching==[edge["approach"]],"alternative entrance approach appeared")
        prior=flood(before,shape,passage,edge["approach"])
        delta={tuple(k["cap"]) for k in edges if tuple(k["approach"]) in prior}
        need(flood(new,shape,passage,edge["approach"])==prior|delta,
             "opened cap escaped its original dry component")
    for here,cap in unused_caps:
        need(not engine.can_step(new,shape,passage,here,direction(here,cap)),"an unrelated story cap opened")
    payload=struct.pack("<5I",3,w,h,3,len(new))+struct.pack(f"<{len(new)}H",*new)
    m.attrs["@data"]=RubyData("Table",payload)
    m.attrs["@events"]={e["event_id"]:event(e) for e in edges}
    raw=serialize(m,engine.EVENT_CLASSES)
    actual,dims,cells=engine.unpack_map(raw)
    need(dims==shape and [i for i,(a,b) in enumerate(zip(cells,before)) if a!=b]==sorted(changed) and
         {k:v for k,v in actual.attrs.items() if k not in ("@data","@events")}==
         {k:v for k,v in baseline.items() if k not in ("@data","@events")},"other geometry or metadata changed")
    ev=actual.attrs["@events"]
    need(set(ev)=={1,2,3},"missing or extra travel events")
    for edge in edges:
        verify_event(ev[edge["event_id"]],edge)
    return raw


def prepare(read_file,mode,spec,town,area,registry,catalog):
    audit=closed.verify(read_file,mode,spec,town,area,registry,catalog)
    edges=plan(audit)
    _,_,passage,_=anchor_pallet(read_file,mode)
    data,_=closed.town.prepare(read_file,mode,town,registry,catalog)
    next_map,_=closed.area.prepare(lambda n:data[n] if n in data else read_file(n),mode,area,registry,catalog)
    data.update(next_map)
    need(set(data)=={INDEX,*[f"Data/Map{i}.rxdata" for i in IDS]},"unexpected output field")
    prior=loads(read_file(INDEX))
    new=loads(data[INDEX])
    need(set(new)==set(prior)|IDS and all(new[k]==v for k,v in prior.items()),"protected index changed")
    used={item[1] for item in closed.PAIRS}
    unused=[(e["approach"],e["blocked"]) for e in area["edges"] if e["role"] not in used]
    need(len(unused)==3,"unexpected number of independent story caps")
    for ident in sorted(IDS):
        name=f"Data/Map{ident}.rxdata"
        scratch=loads(data[name])
        scratch.attrs["@tileset_id"]=1
        key=next(k for k,p in closed.PINS.items() if p["id"]==ident)
        need(hashlib.sha256(serialize(scratch)).hexdigest()==closed.PINS[key]["source_mode_rxdata_sha256"],
             "input no longer matches native closed terrain")
        data[name]=overlay(data[name],[e for e in edges if e["source"]==ident],passage,unused if ident==8012 else [])
    return data,dict(marker=MARKER,native_closed_caps_evidence=NATIVE,
        edges=edges, unchanged_existing_index_entries=len(prior), retained_external_caps=unused,
        hashes={k:hashlib.sha256(v).hexdigest() for k,v in sorted(data.items())},
        native_crossing_tested=False,installed=False,files_written=0)
