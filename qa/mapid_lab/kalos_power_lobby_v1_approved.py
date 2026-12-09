"""Detached approved Power Plant lobby geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="b5c89022a5f4db9d9ba9f625233ddd8c0d33b7519b1e62605a53dbf1638b8d1f"
SHOW="64f884a925e31bbe54ea25dcf51d656c5096060505781e17296834edc8ded4ce"
ROUTES={"E":("R13_SUL",5122),"A":("USINA_CORREDOR",5157)}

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

def geometry():
    raw=Path(__file__).with_name("power-lobby-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw);p=g["ports"];actor=g["actor"]
    need(g["map"]==5158 and g["extent"]==[19,15] and set(p)==ROUTES.keys() and
         [(p[k]["eid"],p[k]["peer"]) for k in ROUTES]==[(1,5122),(2,5157)] and
         [p[k]["coords"] for k in ROUTES]==[[[9,14],[9,13]],[[9,1],[9,2]]] and
         [actor["event"],actor["coords"],actor["cb"]]==[2601,[9,5],"battle(:entrance)"] and
         g["no_event_changes"] and g["no_mounted_gameplay"] and g["proof"]["native_equals_proposal_cell_for_cell"],
         "Wrong approved scope")
    a,b=[list(map(tuple,p[k]["coords"])) for k in ROUTES];npc=tuple(actor["coords"])
    blocked={a[0],b[0],npc}
    f=set(map(tuple,g["same_source_floor"]))
    need(len(f)==len(g["same_source_floor"])==90 and blocked<=f and
         all(0<=x<19 and 0<=y<15 for x,y in f) and
         a[1] in adj(a[0]) and b[1] in adj(b[0]),"Floor drift")
    u,v=walk(f-blocked,a[1]),walk(f-blocked,b[1])
    need(len(u)==len(v)==87 and u[b[1]]==v[a[1]]==13 and
         [min(d[n] for n in adj(npc) if n in d) for d in (u,v)]==[7,2],"Approach drift")
    return g,f

def source(root,g,f):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_power_plant as a
    import kalos_opening_terrain as t
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,a,t)),"Wrong modules")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]};key="USINA_ENTRADA"
    need(reg["source"]==PIN and rows[5158]==g["source"]["row"] and rows[5158]["symbol"]==key,"Wrong registry")
    v=b.opening_layouts(power_plant_mode=True);m=v[key];z=m["local_tile_slots"]
    need(len(z)==15 and all(len(row)==19 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and {(x,y) for y,row in enumerate(z) for x,e in enumerate(row) if e==t.INDOOR["floor"]}==f,"Source floor drift")
    for k,(symbol,id_) in ROUTES.items():
        e=m["links"][symbol];back=v[symbol]["links"][key];o=g["ports"][k]
        need(rows[id_]["symbol"]==symbol and [e["trigger"],e["standing"]]==o["coords"]
             and [back["trigger"],back["standing"]]==o["peer_coords"],"Native seam drift")
    need(a.ACTIONS[key]==((2601,(9,5),"KALOS_POWER_LOBBY_FLARE","battle(:entrance)"),) and
         a.GATES[("R13_SUL",key)][0]=="access" and a.GATES[(key,"USINA_CORREDOR")][0]=="hall",
         "Actor or guarded direction drift")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(g["source"]["ruby"] in rb,"Native pass or battle predicate drift")

if __name__=="__main__":
    g,f=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g,f)
        print("KALOS_POWER_LOBBY_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
          map=5158,preview_sha256=SHOW,dims=[19,15],floor=90,connected=87,steps=13,
          peers=[5122,5157],actor=2601,guarded_edges=2,new_warps=0,events_changed=0,native=False,integrated=False)))
