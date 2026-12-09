"""Detached approved Coumarine hill station geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="d599ef6d827e7dc8db7bef472666da2bd5fc762e792415ee82b9f3200858291e"
SHOW="492a27b83a527d98a9b2fd46318ac3cee24e6bc9136932af111dc443f2101542"
ROUTES={"R":("COUMARINE_ALTA",5037),"M":("COUMARINE_ESTACAO_MARINA",5041)}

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
    raw=Path(__file__).with_name("coumarine-hill-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw);p=g["ports"]
    need(g["id"]==5040 and g["native_and_draft_size"]==[17,13]
         and g["native_actors"]==[] and g["no_metronome_or_new_port"] and set(p)==ROUTES.keys()
         and [(p[k]["event"],p[k]["peer"]) for k in ROUTES]==[(1,5037),(2,5041)]
         and [p[k]["native"] for k in ROUTES]==[[[8,12],[8,11]],[[8,4],[8,5]]]
         and p["M"]["peer_approved_art"]==[[9,4],[9,5]],"Anchor or scope drift")
    a,b=[list(map(tuple,p[k]["native"])) for k in ROUTES]
    blocked={a[0],b[0]};m={}
    for mode,n in (("native",126),("draft",111)):
        f=set(map(tuple,g[mode+"_floor"]));m[mode]=f
        need(len(f)==len(g[mode+"_floor"])==n+2 and all(0<=x<17 and 0<=y<13 for x,y in f)
             and blocked<=f and a[1] in adj(a[0]) and b[1] in adj(b[0]),"Floor drift")
        if mode=="draft":
            need({(x,y) for x,y in f if x in (0,16) or y in (0,12)}=={a[0]},"Extra boundary access")
        d,e=walk(f-blocked,a[1]),walk(f-blocked,b[1])
        need(len(d)==len(e)==n and d[b[1]]==e[a[1]]==6,"Route drift")
    need(m["draft"]<=m["native"] and
         m["native"]-m["draft"]==set(map(tuple,g["blocked_by_proposed_furniture"])),"Furniture drift")
    return g,m["native"]

def source(root,g,f):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_coumarine_rail as a
    import kalos_opening_terrain as t
    need(all(Path(z.__file__).resolve().is_relative_to(root) for z in (b,a,t)),"Wrong module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in c["maps"]};key="COUMARINE_ESTACAO_ALTA"
    need(c["source"]==PIN and rows[5040]==g["pin"]["catalog"] and rows[5040]["symbol"]==key,"Wrong registry")
    v=b.opening_layouts(coumarine_rail_mode=True);m=v[key];z=m["local_tile_slots"]
    need(len(z)==13 and all(len(row)==17 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and {(x,y) for y,row in enumerate(z) for x,e in enumerate(row) if e==t.INDOOR["floor"]}==f,"Source floor drift")
    for k,(symbol,id_) in ROUTES.items():
        e=m["links"][symbol]; back=v[symbol]["links"][key];o=g["ports"][k]
        need(rows[id_]["symbol"]==symbol and [e["trigger"],e["standing"]]==o["native"]
             and [back["trigger"],back["standing"]]==o["peer_native"],"Peer drift")
    need(not a.ACTIONS.get(key) and a.MONORAIL[(key,"COUMARINE_ESTACAO_MARINA")]=="harbor","Actor/boarding drift")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(all(g["pin"][k] in rb for k in ("physical","board")),"Native boarding guard drift")

if __name__=="__main__":
    g,f=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g,f)
        print("KALOS_COUMARINE_HILL_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
          map=5040,preview_sha256=SHOW,dims=[17,13],connected=[126,111],steps=[6,6],
          peers=[5037,5041],new_warps=0,events_changed=0,native=False,integrated=False)))
