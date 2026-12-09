"""Detached Coumarine canopy geometry; never activate gate or Ramos scripts."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="1b7c992dfb92420412f5bfe4baf9a229575cff29c2626b499df62e3631dc35e1"
SHOW="7153934c26d7fd4a04e916306153de4b46e1cbd41cb9e33888f371e9f4c01662"
COL="5c518ea1fca9bfaf3160d9c546e770a7d85329f2dd6bb57de5f21e45e760a270"
COPA="COUMARINE_COPA";INSIDE="GINASIO_COUMARINE"

def need(ok,msg):
    if not ok:raise ValueError(msg)

def near(p):
    x,y=p
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def walk(start,dry):
    q=deque([start]);d={start:0}
    need(start in dry,"blocked origin")
    while q:
        at=q.popleft()
        for p in near(at):
            if p in dry and p not in d:d[p]=d[at]+1;q.append(p)
    return d

def verify(a):
    need((a["private_only"],a["map"],a["dims"])==(True,5039,[75,51]),"wrong draft")
    p=a["port"]
    need(tuple(p[k] for k in ("event","native_trigger","native_standing","target","arrival","return_event","return_trigger",
                              "return_standing","return_arrival","draft_trigger","draft_standing"))==
         (1,[12,16],[12,15],5056,[14,3],2,[14,2],[14,3],[12,15],[37,50],[37,47]),"sole connection drift")
    dry={tuple(q) for q in a["floor"]};s=(37,47);d=walk(s,dry)
    need(d.keys()==dry and len(dry)==len(a["floor"])==1103 and
         all(0<x<74 and 0<y<50 for x,y in dry),"walkability or border changed")
    t={(37,18),(39,16),(35,16),(37,14)}&dry
    need((37,16) not in dry and min(d[k] for k in t)==min(walk(k,dry)[s] for k in t)==29,"Ramos approach drift")
    need(not (t&walk(s,{p for p in dry if p[1]!=43}).keys()),"extra route around access bridge")

def source(path):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_coumarine_gym as g
    need(all(Path(m.__file__).resolve().is_relative_to(path) for m in (b,g)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={m["id"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and rows[5039]["symbol"]==COPA and rows[5039]["geometry_sha256"]==GEOM and
         rows[5056]["symbol"]==INSIDE,"catalog drift")
    need(COPA not in b.opening_layouts(coumarine_rail_mode=True),"canopy in early profile")
    layout=b.opening_layouts(coumarine_gym_mode=True)
    view=layout[COPA];out=view["links"][INSIDE];inc=layout[INSIDE]["links"][COPA]
    need(set(view["links"])=={INSIDE} and COPA not in layout["COUMARINE_ALTA"]["links"] and
         len(view["local_tile_slots"])==17 and all(len(row)==25 for row in view["local_tile_slots"]),"wrong source shape")
    need([out["trigger"],out["standing"],inc["trigger"],inc["standing"]]==[[12,16],[12,15],[14,2],[14,3]],"source pair drift")
    need(g.GATES.get((INSIDE,COPA))==("canopy","two independent trellis latches") and (COPA,INSIDE) not in g.GATES,
         "canopy guard drift")
    pg=b.event_page(warp=(5039,12,15),touch=True);g.gate(pg,"canopy")
    commands=pg.attrs["@list"]
    need(commands[0].attrs["@parameters"]==[12,b"BlueKalosCoumarineGym.canopy_open?"] and
         commands[1].attrs["@code"]==201 and commands[1].attrs["@indent"]==1,"source guard command drift")
    src=Path(g.__file__).read_text()
    need(all(mark in src for mark in ('(2101, (12, 5), "KALOS_LEADER_RAMOS", "ramos")',
         '"KALOS_RAMOS_WEST_LATCH"','"KALOS_RAMOS_EAST_LATCH"')),"native event ownership drift")

if __name__=="__main__":
    data=Path(__file__).with_name("copa-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==COL,"unapproved geometry")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_COPA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5039,preview_sha256=SHOW,reachable=1103,dry_each_way=29,return_to=5056,
            source_latches_preserved=2,events_changed=0,native=False,published=False),sort_keys=True))
