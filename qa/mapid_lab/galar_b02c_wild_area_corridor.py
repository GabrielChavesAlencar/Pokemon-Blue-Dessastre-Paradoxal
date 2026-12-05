"""B02c: build the four-map dry route as a detached test proposal only."""
from collections import deque
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import galar_east_lake_axewell as lake
import galar_meetup_spot as meetup
import galar_motostoke as city
import galar_postwick_pilot as p
import galar_rolling_fields as rolling

MODULES = {m.MID:m for m in (meetup,rolling,lake,city)}
IDS = tuple(MODULES)
OPEN_TILE = 484  # dirt role from the exact Kanto Outside proof
MARKER = "MAPID_GALAR_B02C_WILD_AREA_CORRIDOR_DETACHED_OK"
START, FINISH = (7038,28,12),(7002,51,11)
PLAN = json.loads("{\"schema\":\"blue-mapid-galar-b02c-corridor-detached-v1\",\"ids\":[7038,7039,7042,7002],\"scratch_only\":true,\"enabled_in_product\":false,\"records\":[[7038,\"N\",15,7039,\"S\",25],[7039,\"N\",39,7042,\"S\",39],[7042,\"N\",34,7002,\"S\",51]],\"keep_closed\":[[7038,28,11],[7038,13,0],[7038,14,0],[7038,16,0],[7038,17,0],[7039,0,25],[7039,12,0],[7039,56,0],[7042,0,4],[7042,57,6],[7002,0,7],[7002,61,7],[7002,51,10],[7002,10,20],[7002,52,5],[7002,30,5],[7002,9,5],[7002,7,14],[7002,47,37],[7002,15,39]],\"activate\":{\"trains\":false,\"elevators\":false,\"pokedex\":false,\"shops\":false,\"raid\":false,\"saves\":false},\"prerequisite_runs\":[47471502347,47471830517,47472098268,47473050278]}")
RECORDS = PLAN["records"]
CLOSED = {tuple(q) for q in PLAN["keep_closed"]}
SOURCES = {
    7038:"galar_meetup_spot_layout.json", 7039:"galar_rolling_fields_layout.json",
    7042:"galar_east_lake_axewell_layout.json", 7002:"galar_motostoke_layout.json",
}
LAWN = {7038:".PQ",7039:".P",7042:".PQ",7002:"LT"}
LOCKED_SLOT1 = {
    7002:"42ffb8a36de271bda8919c283ee1e847a13e89faa18e69ac5ed45d57118f96ee",
    7038:"1b099a264740cc3d64e5f89c81c45a84446b39d7a2350b6c7b98b34ab14042e5",
    7039:"4d124de30ecb082e0b77dfd2e9deff7cdd1c75ac3782dd7b78b4919ef95ea463",
    7042:"89bf0e5ec86a91ad70ed9150cb807c38cfc42cf6171c92e71ffff3a44077bcea",
}


def digest(raw):
    return sha256(raw).hexdigest()


def read(name):
    return json.loads((p.HERE/name).read_bytes())


def validate(plan):
    p.check(plan==PLAN and plan["scratch_only"] is True and plan["enabled_in_product"] is False
            and all(value is False for value in plan["activate"].values()),
            "the detached recipe gained an unreviewed seam, gate, service or product activation")


def cap(mid, side, x):
    w,h = MODULES[mid].SIZE
    p.check(0 < x < w-1 and side in ("N","S"), "invalid seam direction or border coordinate")
    return mid,x,0 if side=="N" else h-1


def route(start, goal, allowed, pairs):
    todo=deque([start])
    parent={start:None}
    while todo:
        at=todo.popleft()
        if at == goal:
            seq=[]
            while at is not None:
                seq.append(at)
                at=parent[at]
            return seq[::-1]
        mid,x,y=at
        cardinal=[(mid,x+dx,y+dy) for dx,dy in ((-1,0),(1,0),(0,-1),(0,1))]
        if at in pairs:
            cardinal.append(pairs[at])
        for there in cardinal:
            if there in allowed and there not in parent:
                parent[there]=at
                todo.append(there)
    raise ValueError("no dry route through the three exact paired boundaries")


def map_runs(steps):
    return [m for i,(m,*_) in enumerate(steps) if i==0 or m!=steps[i-1][0]]


def project(plan,layouts,base):
    validate(plan)
    p.check(set(base)==set(layouts)==set(IDS),"missing map or scope expanded beyond four owners")
    pairs={}
    for mid,side,x,other,oside,ox in RECORDS:
        a,b=cap(mid,side,x),cap(other,oside,ox)
        p.check(a not in pairs and b not in pairs and side=="N" and oside=="S",
                "duplicate, non-reciprocal or wrongly oriented owned cap")
        pairs[a],pairs[b]=b,a
    p.check(len(pairs)==6 and not pairs.keys()&CLOSED,"a nonparticipating cap was opened")
    output,edits,allowed,palettes={},[],set(),set()
    for mid,mod in MODULES.items():
        doc=layouts[mid]
        cells,by=mod.geometry(doc)
        raw=base[mid]
        original=p.loads(raw)
        props=original.attrs
        pid=props["@tileset_id"]
        p.check(type(pid) is int and pid>0 and original.name=="RPG::Map" and
                raw==mod.wrap_map(cells,pid),"sealed map bytes changed from pinned authored layout")
        p.check(digest(mod.wrap_map(cells,1))==LOCKED_SLOT1[mid],
                "source layout no longer matches its independently green canonical hash")
        palettes.add(pid)
        w,h=mod.SIZE
        allowed.update((mid,*point) for s in LAWN[mid] for point in by[s])
        p.check(all((x,y) in by["B"] or (x,y) in by.get("F",set()) or
                    (x,y) in by.get("S",set()) for owner,x,y in CLOSED if owner==mid),
                "station, off-route margin, city facade or lift is no longer sealed")
        expected=set()
        for owner,x,y in pairs:
            if mid!=owner:
                continue
            i=y*w+x
            # Check both the sealed perimeter cell and the inside dry cell.
            inner=(x,1 if y==0 else h-2)
            old=cells[i]
            p.check((x,y) in by["B"] and (mid,*inner) in allowed and old==808+x%2 and
                    cells[i+w*h]==cells[i+2*w*h]==0,
                    "a proposed seam cap is no longer reviewed ordinary earth")
            cells[i]=OPEN_TILE
            expected.add(i)
            allowed.add((mid,x,y))
            edits.append({"id":mid,"xy":[x,y],"layer":0,"from":old,"to":OPEN_TILE})
        new=mod.wrap_map(cells,pid)
        decoded=p.loads(new).attrs
        _,before=p.table_values(props["@data"])
        _,after=p.table_values(decoded["@data"])
        p.check(expected=={i for i,(a,b) in enumerate(zip(before,after,strict=True)) if a!=b}
                and all(decoded[k]==v for k,v in props.items() if k!="@data"),
                "a byte edit crept outside the six layer-zero cells")
        output[mid]=new
    p.check(len(palettes)==1,"the four-map fixture changed its actual Kanto palette")
    p.check(not allowed&CLOSED and len(edits)==6,"dry route crossed a protected checkpoint")
    out,back=route(START,FINISH,allowed,pairs),route(FINISH,START,allowed,pairs)
    p.check(map_runs(out)==list(IDS) and map_runs(back)==list(reversed(IDS))
            and len(out)==len(back),"wrong map order or non-reciprocal path")
    return output,{"marker":MARKER,"ids":list(IDS),"border_edits":edits,"proposed":RECORDS,
                   "outbound_steps":len(out)-1,"return_steps":len(back)-1,
                   "closed_caps":len(CLOSED),"native":False,"production_links":0,
                   "station_open":False,"active_elevators":0,"saves_changed":False,
                   "before_sha256":{mid:digest(base[mid]) for mid in IDS},
                   "after_sha256":{mid:digest(output[mid]) for mid in IDS}}


def stage(game,output):
    game,output=game.resolve(strict=True),output.resolve()
    p.check(not os.path.lexists(output) and output.parent.is_dir() and
            not output.is_relative_to(game) and not game.is_relative_to(output),
            "select a new detached output folder outside the game")
    inputs=("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/map_connections.dat")
    before={k:digest(p.safe_file(game,k,8_000_000)) for k in inputs}
    graph=p.loads(p.safe_file(game,"Data/map_connections.dat",8_000_000))
    p.check(isinstance(graph,list) and all(isinstance(row,list) and len(row)==6 and
            not set(IDS)&{row[0],row[3]} for row in graph),"input already contains a regional seam")
    layouts={mid:read(name) for mid,name in SOURCES.items()}
    with TemporaryDirectory(prefix=".galar-b02c-",dir=output.parent) as scratch:
        work=Path(scratch)
        base={}
        for mid,mod in MODULES.items():
            trial=work/str(mid)
            mod.stage(game,trial,layouts[mid])
            base[mid]=(trial/f"Map{mid}.rxdata").read_bytes()
        pid=p.loads(base[IDS[0]]).attrs["@tileset_id"]
        pal=p.loads(p.safe_file(game,"Data/Tilesets.rxdata",8_000_000))[pid].attrs
        _,passage=p.table_values(pal["@passages"])
        _,priority=p.table_values(pal["@priorities"])
        _,tags=p.table_values(pal["@terrain_tags"])
        p.check(passage[OPEN_TILE]&15==0 and priority[OPEN_TILE]==tags[OPEN_TILE]==0,
                "the exact Kanto proposal tile is not plain walkable dirt")
        files,proof=project(read("galar_b02c_wild_area_corridor.json"),layouts,base)
        p.check(all(digest(p.safe_file(game,k,8_000_000))==v for k,v in before.items()),
                "existing map graph, index or palette changed before export")
        out=work/"result"
        out.mkdir()
        for mid,raw in files.items():
            (out/f"Map{mid}.rxdata").write_bytes(raw)
        csv="".join(f"{mid},North,{x},{other},South,{ox}\n" for mid,_,x,other,_,ox in RECORDS)
        (out/"PROPOSED_GALAR_WILD_AREA_CONNECTIONS.txt").write_bytes(csv.encode("ascii"))
        (out/"corridor-receipt.json").write_text(json.dumps(proof,indent=2)+"\n",encoding="utf8")
        p.check(not os.path.lexists(output),"another process claimed detached output")
        out.rename(output)
    return proof


if __name__ == "__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: galar_b02c_wild_area_corridor.py <immutable Kanto Lab> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
