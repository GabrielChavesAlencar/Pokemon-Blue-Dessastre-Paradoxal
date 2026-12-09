"""Detached approved Shalour arena geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="e4428c4238a6fc67c6e0a30838af3199e0f8bd535a1b8f1a1d43e657323c2e5d"
SHOW="7ef6db5159b27cfb75b59093756f8eb6cd199b03cb4f3cc4cb24f66834e673b6"
ROUTES={"E":("SHALOUR",5140),"A":("ARENA_SHALOUR",5017)}

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def adj(p):
    x,y=p
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def walk(cells,start):
    need(start in cells,"Blocked start")
    q=deque([start]); d={start:0}
    while q:
        p=q.popleft()
        for n in adj(p):
            if n in cells and n not in d:
                d[n]=d[p]+1
                q.append(n)
    return d

def verified(raw, dims, port, actor, count, steps):
    a=set(map(tuple,raw)); at,stand=map(tuple,port); actor=tuple(actor); w,h=dims
    need(len(a)==len(raw)==count+2 and all(0<=x<w and 0<=y<h for x,y in a)
         and {at,actor}<=a and stand in adj(at),"Bad floor mask or approach")
    need({(x,y) for x,y in a if x in (0,w-1) or y in (0,h-1)}==({(x,14) for x in range(7,12)} if dims==[19,15] else {at}),"Edge-floor drift")
    dry=a-{at,actor};d=walk(dry,stand); near=[q for q in adj(actor) if q in d]
    need(len(d)==count and near and min(d[q] for q in near)==min(walk(dry,q)[stand] for q in near)==steps,
         "Actor access drift")
    return a

def geometry():
    raw=Path(__file__).with_name("shalour-arena-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw); p=g["port"]; a=g["actor"]
    need(g["map"]==5017 and g["native"]==[19,15] and g["proposal"]==[29,28] and
         g["disc_width_height_tiles"]==[15,15] and g["ref_perspective_not_metric"] and
         g["no_additional_actors_ports_gates_mechanics"] and g["pin"]["source"]==PIN and
         (p["event"],p["peer"],p["peer_event"])==(1,5058,2) and
         p["peer_approved_visual"]==[[21,12],[21,11]] and p["visual_only"]==[[14,27],[14,26]] and
         a["event"]==1501 and a["visual_only"]==[14,9],"Wrong approved map scope")
    f=verified(g["native_floor"],g["native"],p["native"],a["native"],114,8)
    d=verified(g["candidate_floor"],g["proposal"],p["visual_only"],a["visual_only"],197,16)
    need(not d&set(map(tuple,g["blocked_scenic"])),"Scenic arms can be traversed")
    return f,g

def source(root,f,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_shalour_gym as a
    import kalos_opening_terrain as t
    need(all(Path(q.__file__).resolve().is_relative_to(root) for q in (b,a,t)),"Wrong source module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in c["maps"]}; key,peer="ARENA_SHALOUR","GINASIO_SHALOUR"
    need(c["source"]==PIN and rows[5017]["symbol"]==key and rows[5058]["symbol"]==peer and
         rows[5017]["geometry_sha256"]==g["pin"]["geom"],"Wrong source catalog")
    view=b.opening_layouts(shalour_gym_mode=True); m=view[key]; z=m["local_tile_slots"]
    need(len(z)==15 and all(len(row)==19 for row in z) and set(m["links"])=={peer} and
         {(x,y) for y,row in enumerate(z) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==f,"Native floor drift")
    e=m["links"][peer]; back=view[peer]["links"][key]
    need([e["trigger"],e["standing"]]==g["port"]["native"] and
         [back["trigger"],back["standing"]]==g["port"]["peer_native"],"Native peer drift")
    need(a.EVENTS[key]==((1501,(9,4),"KALOS_SHALOUR_KORRINA","korrina"),) and
         a.GATES[(peer,key)][0]=="arena" and len(a.TRAINERS)==4,"Native gate/actor drift")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(all(k in rb for k in ("gym_open? && wins(local) == TRAINERS.length","def self.korrina",
         "arena_open? && ready?","BlueRegions.award(state, REGION, BADGE)",":TM98","RUMBLE")),"Rewards/gate drift")

if __name__=="__main__":
    f,g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),f,g)
        print("KALOS_SHALOUR_ARENA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5017,preview_sha256=SHOW,draft_dims=[29,28],draft_walk=[199,197],draft_step=16,
           native_dims=[19,15],native_walk=[116,114],native_step=8,peer=5058,wins_required=4,
           new_warps=0,events_changed=0,native=False,integrated=False)))
