"""Detached approved Coumarine trellis geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="f11ebbba4f607754059f20322023d48fe650088528e7198d8ea787a44d4e9c11"
SHOW="314170f3ae2322d45abb774314a5e22141cdf87cd873a9c78d20435c84460c53"
ROUTES={"E":("COUMARINE_ALTA",5037),"C":("COUMARINE_COPA",5039)}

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
    raw=Path(__file__).with_name("coumarine-trellis-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw);p=g["port_nodes"]
    need(g["map"]==5056 and g["native_size"]==[29,24] and g["draft_size"]==[41,43] and
         set(p)==ROUTES.keys() and [(p[k]["event"],p[k]["peer"]) for k in ROUTES]==[(1,5037),(2,5039)] and
         [p[k]["draft"] for k in ROUTES]==[[[20,42],[20,41]],[[20,2],[20,3]]] and
         g["e2_requires_real_rival_and_both_latches"] and g["ladder_and_nets_scenic"] and g["no_native_change"],
         "Wrong approved scope")
    masks={}
    for mode,idx,n,steps in (("native",2,271,29),("draft",3,692,58)):
        raw=g["floor_"+mode];f=set(map(tuple,raw));masks[mode]=f;w,h=g[mode+"_size"]
        a,b=[list(map(tuple,p[k][mode])) for k in ROUTES]
        actors={k:tuple(v[idx]) for k,v in g["actors"].items()}; taken={a[0],b[0]}|set(actors.values())
        need(len(taken)==9 and taken<=f and len(f)==len(raw)==n+9 and all(0<=x<w and 0<=y<h for x,y in f)
             and a[1] in adj(a[0]) and b[1] in adj(b[0]),"Bad geometry")
        d,e=walk(f-taken,a[1]),walk(f-taken,b[1])
        need(len(d)==len(e)==n and d[b[1]]==e[a[1]]==steps,"Routes drift")
        for k,at in actors.items():
            need([min(z[q] for q in adj(at) if q in z) for z in (d,e)]==g["proof"][mode]["dist_to_actors"][k],
                 "Contact drift")
    return g,masks["native"]

def source(root,g,f):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_coumarine_gym as a
    import kalos_opening_terrain as t
    need(all(Path(z.__file__).resolve().is_relative_to(root) for z in (b,a,t)),"Wrong modules")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={v["id"]:v for v in reg["maps"]};key="GINASIO_COUMARINE"
    need(reg["source"]==PIN and rows[5056]["symbol"]==key and
         [rows[5056]["width"],rows[5056]["height"]]==[29,24],"Wrong registry")
    v=b.opening_layouts(coumarine_gym_mode=True);m=v[key];z=m["local_tile_slots"]
    need(len(z)==24 and all(len(row)==29 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and {(x,y) for y,row in enumerate(z) for x,e in enumerate(row) if e==t.INDOOR["floor"]}==f,
         "Source floor or port drift")
    for k,(symbol,id_) in ROUTES.items():
        e=m["links"][symbol]; back=v[symbol]["links"][key];o=g["port_nodes"][k]
        need(rows[id_]["symbol"]==symbol and [e["trigger"],e["standing"]]==o["native"]
             and [back["trigger"],back["standing"]]==o["peer_native"],"Peer drift")
    need([(eid,list(xy),cb) for eid,xy,_,cb in a.ACTIONS[key]]==
         [(v[0],v[2],cb) for v,cb in zip(g["actors"].values(),
          ["guide","ranger(:chaise)","ranger(:maurice)","ranger(:brooke)","ranger(:twiggy)","latch(:west)","latch(:east)"])],
         "Actor drift")
    need(a.GATES[("COUMARINE_ALTA",key)][0]=="gym" and a.GATES[(key,"COUMARINE_COPA")][0]=="canopy",
         "Wrong guarded edges")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(all(k in rb for k in ('local["coumarine_rival_won"] == true',
        "gym_open? && LATCHES.values.all? { |key| local[key] == true }","def self.latch(side)")),"Guard drift")

if __name__=="__main__":
    g,f=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g,f)
        print("KALOS_COUMARINE_TRELLIS_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5056,preview_sha256=SHOW,native_dims=[29,24],draft_dims=[41,43],connected=[271,692],
           steps=[29,58],peers=[5037,5039],contacts=7,independent_latches=2,
           new_warps=0,events_changed=0,native=False,integrated=False)))
