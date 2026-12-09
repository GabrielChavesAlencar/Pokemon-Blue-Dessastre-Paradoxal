"""Detached approved Coumarine Route 13 gate geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="289c8fb75dc80fd7fcdc72c2e96d53db3bc6d7ab94cf36b261c1b24ca7217f07"
SHOW="cb6a042675cdc242fc8e729cee4cc55049b55c331bffbd31416c88403bd9ebf4"
ROUTES={"N":("COUMARINE_ALTA",5037),"S":("R13_NORTE",5121)}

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
    raw=Path(__file__).with_name("coumarine-gate-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw);p=g["ports"];act=g["actors"]
    need(g["map"]==5107 and g["native_and_visual_dims"]==[15,12] and set(p)==ROUTES.keys()
         and [(p[k]["event"],p[k]["peer"]) for k in ROUTES]==[(1,5037),(2,5121)] and
         [(x[0],x[2]) for x in act.values()]==[(2501,[5,5]),(2502,[9,5]),(2503,[7,7])] and
         g["unique_touch_route"] and g["no_move_and_no_activation"],"Wrong scope")
    a,b=[list(map(tuple,p[k]["here"])) for k in ROUTES]
    npc=[tuple(act[k][2]) for k in ("S","D")];touch=tuple(act["P"][2]);m={}
    blocked={a[0],b[0],*npc}
    for mode,n in (("native",104),("draft",98)):
        f=set(map(tuple,g["floors_"+mode]));m[mode]=f
        need(len(f)==len(g["floors_"+mode])==n+4 and all(0<=x<15 and 0<=y<12 for x,y in f)
             and blocked|{touch}<=f,"Floor drift")
        need({(x,y) for x,y in f if x in (0,14) or y in (0,11)}=={a[0],b[0]},"New boundary path")
        d,e=walk(f-blocked,a[1]),walk(f-blocked,b[1])
        need(len(d)==len(e)==n and d[b[1]]==e[a[1]]==9 and [d[touch],e[touch]]==[6,3] and
             b[1] not in walk(f-blocked-{touch},a[1]),"Scene bypass or route drift")
        for at in npc:
            need([min(z[q] for q in adj(at) if q in z) for z in (d,e)]==[5,6],"NPC access drift")
    need(m["draft"]<=m["native"] and m["native"]-m["draft"]==set(map(tuple,g["draft_only_furniture"])),
         "Furniture drift")
    return g,m["native"]

def source(root,g,f):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_mountain_dex as a
    import kalos_opening_terrain as t
    need(all(Path(z.__file__).resolve().is_relative_to(root) for z in (b,a,t)),"Wrong module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in c["maps"]};key="PORTAO_MONTANHA"
    need(c["source"]==PIN and rows[5107]==g["source"]["map"] and rows[5107]["symbol"]==key,"Wrong registry")
    v=b.opening_layouts(mountain_dex_mode=True);m=v[key];z=m["local_tile_slots"]
    need(len(z)==12 and all(len(row)==15 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and {(x,y) for y,row in enumerate(z) for x,e in enumerate(row) if e==t.INDOOR["floor"]}==f,"Source floor drift")
    for k,(symbol,id_) in ROUTES.items():
        e=m["links"][symbol];back=v[symbol]["links"][key];o=g["ports"][k]
        need(rows[id_]["symbol"]==symbol and [e["trigger"],e["standing"]]==o["here"]
             and [back["trigger"],back["standing"]]==o["peer_native"],"Native peer drift")
    need([(eid,list(xy),touch) for eid,xy,_,touch in a.NPCS]==
         [(2501,[5,5],False),(2502,[9,5],False),(2503,[7,7],True)],"Native scene drift")
    need(a.CITY_GATE==("COUMARINE_ALTA",key) and
         "route13_gate = mountain_dex.CITY_GATE" in Path(b.__file__).read_text(encoding="utf-8"),"City gate drift")
    need(g["source"]["ruby"]==(Path(a.__file__).parent/"KalosMountainDex.rb").read_text(encoding="utf-8"),
         "Regional slot rule drift")

if __name__=="__main__":
    g,f=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g,f)
        print("KALOS_COUMARINE_GATE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
          map=5107,preview_sha256=SHOW,dims=[15,12],connected=[104,98],steps=[9,9],peers=[5037,5121],
          mandatory_touch=2503,existing_regional_slot=True,new_warps=0,events_changed=0,native=False,integrated=False)))
