"""Read-only traversal audit for a staged Paldea MapID candidate.

This proves geometry, ownership and potential links, not battles or story
conditions at runtime. No read of save files and no writes to a game root.
"""
import argparse
from collections import defaultdict, deque
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import loads
from stage_approved_opening_art import child, require

def unpack_table(blob):
    raw=blob.data
    dim,w,h,planes,count=unpack_from("<5I",raw)
    require((dim,h,planes,w)==(1,1,1,count) and len(raw)==20+2*count,"Unexpected tileset table")
    return unpack_from(f"<{count}H",raw,20)

def nearby(p):
    x,y=p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def partition(cells):
    remain=set(cells)
    result={}
    group=0
    while remain:
        start=min(remain)
        remain.remove(start)
        work=deque([start])
        result[start]=group
        while work:
            for adjacent in nearby(work.popleft()):
                if adjacent not in remain:
                    continue
                remain.remove(adjacent)
                result[adjacent]=group
                work.append(adjacent)
        group+=1
    return result

def walk(graph,start):
    seen={start}
    pending=deque([start])
    while pending:
        for nxt in graph[pending.popleft()]:
            if nxt in seen:
                continue
            seen.add(nxt)
            pending.append(nxt)
    return seen

def page_guarded(page,cmd):
    c=page.attrs.get("@condition")
    flags=("switch1","switch2","variable","self_switch")
    return cmd.attrs["@indent"]!=0 or bool(c and any(c.attrs.get("@"+k+"_valid") for k in flags))

def map_groups(m,shape,cells,tileset,normal_tiles):
    require(tileset and tileset.attrs["@id"]==m.attrs["@tileset_id"],"Unknown managed geometry palette")
    w,h=shape
    area=w*h
    p=unpack_table(tileset.attrs["@passages"])
    t=unpack_table(tileset.attrs["@terrain_tags"])
    land=set()
    for i,val in enumerate(cells[:area]):
        if val not in normal_tiles or cells[i+area] or cells[i+2*area]:
            continue
        # No guessed dry tiles: zero directional barriers, no water terrain.
        if val<len(p) and val<len(t) and p[val]==0 and t[val] not in (5,6,7,8,9):
            land.add((i%w,i//w))
    for event in m.attrs["@events"].values():
        if any(not page.attrs.get("@through") for page in event.attrs["@pages"]):
            land.discard((event.attrs["@x"],event.attrs["@y"]))
    return partition(land)

def audit(base,recipe):
    base=base.resolve(strict=True)
    cfg=json.loads(recipe.read_bytes())
    files=cfg["native_map_pins"]
    require(files and all(k.isdigit() and 8000<=int(k)<=8999 for k in files),"Expected explicit Paldea native MapIDs")
    raw_tiles=child(base,"Data/Tilesets.rxdata").read_bytes()
    require(sha256(raw_tiles).hexdigest()==cfg["native_tilesets_sha256"],"Native Tilesets drift")
    tiles=loads(raw_tiles)
    coords={}
    objects={}
    for name,pin in files.items():
        mid=int(name)
        raw=child(base,f"Data/Map{mid}.rxdata").read_bytes()
        require(sha256(raw).hexdigest()==pin,"Native map drift")
        m,shape,cells=read_cells(raw)
        slot=m.attrs["@tileset_id"]
        signed_land=set(cfg["signed_land_tiles"][name])
        require(signed_land and all(type(x) is int and x>=384 for x in signed_land),"Missing certified dry geometry owner")
        coords[mid]=map_groups(m,shape,cells,tiles[slot],signed_land)
        require(coords[mid],"No traversable signed tiles")
        objects[mid]=m
    open_graph=defaultdict(set)
    possible=defaultdict(set)
    gated=0
    bad=[]
    external=[]
    for mid,obj in objects.items():
        for index,event in obj.attrs["@events"].items():
            p=(event.attrs["@x"],event.attrs["@y"])
            for page in event.attrs["@pages"]:
                for op in page.attrs["@list"]:
                    if op.attrs["@code"]!=201:
                        continue
                    params=op.attrs["@parameters"]
                    if len(params)!=6 or params[0]!=0:
                        bad.append([mid,index,"dynamic_destination"])
                        continue
                    target,x,y=params[1:4]
                    if target not in objects:
                        external.append([mid,index,target,x,y])
                        continue
                    if (x,y) not in coords[target]:
                        bad.append([mid,index,"target_not_dry",target,x,y])
                        continue
                    sources={coords[mid][xy] for xy in [p,*nearby(p)] if xy in coords[mid]}
                    if not sources:
                        bad.append([mid,index,"no_dry_actor_approach"])
                        continue
                    dst=(target,coords[target][(x,y)])
                    guarded=page_guarded(page,op)
                    gated+=int(guarded)
                    for source in sources:
                        possible[(mid,source)].add(dst)
                        if not guarded:
                            open_graph[(mid,source)].add(dst)
    first,x,y=cfg["start"]
    require(first in coords and (x,y) in coords[first],"Starting position is not on a signed dry cohort")
    start=(first,coords[first][(x,y)])
    always=walk(open_graph,start)
    any_scope=walk(possible,start)
    stops={}
    for tag,(mid,x,y) in cfg["waypoints"].items():
        found=coords.get(mid,{}).get((x,y))
        state="not_certified"
        if found is not None:
            addr=(mid,found)
            state="unconditional" if addr in always else "conditional_only" if addr in any_scope else "disconnected"
        stops[tag]={"map_id":mid,"x":x,"y":y,"reach":state}
    return {"qa_only":True,"runtime_validated":False,"signed_maps":len(objects),
            "unconditional_mapids":sorted({m for m,_ in always}),
            "potential_mapids":sorted({m for m,_ in any_scope}),
            "conditional_events":gated,"native_transfer_issues":bad,"out_of_scope_transfers":external,"waypoints":stops}

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("base",type=Path)
    a.add_argument("recipe",type=Path)
    p=a.parse_args()
    print(json.dumps(audit(p.base,p.recipe),indent=2))
