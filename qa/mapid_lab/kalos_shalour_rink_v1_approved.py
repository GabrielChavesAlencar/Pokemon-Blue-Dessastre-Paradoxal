"""Detached approved Shalour rink geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="3b059b63a2128a41f2c29d7059fc06e91df3aa2719a1eae88f19c2ff6e113ea7"
SHOW="837c0447d47a5b405ff0b30aba06a5b1ef75da2e15848026d7764201993d9c58"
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

def layout(raw,p,what,index,shape,counts,actors):
    f=set(map(tuple,raw))
    need(len(f)==len(raw)==counts[0] and all(0<=x<shape[0] and 0<=y<shape[1] for x,y in f),"Floor drift")
    ports={k:list(map(tuple,v[what])) for k,v in p["ports"].items()}
    act={k:tuple(v[index]) for k,v in p["actors"].items()}
    blocked={z[0] for z in ports.values()}|set(act.values())
    need(blocked<=f and len(blocked)==7 and all(s in adj(t) for t,s in ports.values()),"Anchor drift")
    dry=f-blocked; d={k:walk(dry,s) for k,(_,s) in ports.items()}
    need(len(dry)==len(d["E"])==len(d["A"])==counts[1]
         and d["E"][ports["A"][1]]==d["A"][ports["E"][1]]==counts[2],"Passage drift")
    for k,c in zip(act,actors):
        probes=[min(dist[q] for q in adj(act[k]) if q in dist) for dist in d.values()]
        need(probes==c and list(p["tests"][what]["actor_nearest"][k].values())==c,"Contact drift")
    return f

def geometry():
    raw=Path(__file__).with_name("shalour-rink-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw); p=g["proof"]; o=p["ports"]
    need(p["id"]==5058 and p["no_plan_or_exact_metric_from_perspective"] and p["draft_dims"]==[43,41]
         and p["current_dims"]==[29,24] and set(o)==ROUTES.keys() and [o[k]["peer"] for k in ROUTES]==[5140,5017]
         and [o[k]["draft"] for k in ROUTES]==[[[21,40],[21,39]],[[21,12],[21,11]]]
         and [o[k]["id"] for k in ROUTES]==[1,2] and p["arena_gate"]=="4 vitórias válidas"
         and p["no_native_skating_rail_or_event_touched"] and p["absent_actor_korrina_belongs_5017"],"Scope drift")
    f=layout(g["native"],p,"native",2,[29,24],[281,274,31],[[1,28],[13,20],[13,20],[21,8],[21,10]])
    layout(g["draft"],p,"draft",3,[43,41],[816,809,56],[[1,53],[26,28],[24,30],[47,13],[45,13]])
    return f,p

def source(root,f,p):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_shalour_gym as a
    import kalos_opening_terrain as t
    need(all(Path(q.__file__).resolve().is_relative_to(root) for q in (b,a,t)),"Wrong source modules")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in c["maps"]};key="GINASIO_SHALOUR"
    need(c["source"]==PIN and rows[5058]["symbol"]==key and rows[5058]["geometry_sha256"]==p["nativity_sha"],
         "Wrong source catalog")
    view=b.opening_layouts(shalour_gym_mode=True); m=view[key]; z=m["local_tile_slots"]
    need(len(z)==24 and all(len(row)==29 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and {(x,y) for y,row in enumerate(z) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==f,"Native floor drift")
    for k,(name,id_) in ROUTES.items():
        e=m["links"][name];back=view[name]["links"][key];port=p["ports"][k]
        need(rows[id_]["symbol"]==name and [e["trigger"],e["standing"]]==port["native"] and
             [back["trigger"],back["standing"]]==port["peer_native"],"Native peer drift")
    need([(n,list(xy),call) for n,xy,_,call in a.EVENTS[key]]==
         [(v[0],v[2],call) for v,call in zip(p["actors"].values(),
           ["guide","trainer(:shun)","trainer(:dash)","trainer(:rolanda)","trainer(:kate)"])],"Actor drift")
    need(a.GATES[(key,"ARENA_SHALOUR")][0]=="arena" and a.GATES[("SHALOUR",key)][0]=="gym" and
         len(a.TRAINERS)==4,"Gate threshold drift")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(all(s in rb for s in ("BlueKalosShalourTower.gym_open? == true","wins(local) == TRAINERS.length",
         "TRAINERS.values.count { |info| local[info[2]] == true }")),"Gate predicate drift")

if __name__=="__main__":
    f,p=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),f,p)
        print("KALOS_SHALOUR_RINK_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5058,preview_sha256=SHOW,draft_dims=[43,41],draft_walk=[816,809],draft_step=56,
           native_dims=[29,24],native_walk=[281,274],native_step=31,peers=[5140,5017],
           wins_required=4,new_warps=0,events_changed=0,native=False,integrated=False)))
