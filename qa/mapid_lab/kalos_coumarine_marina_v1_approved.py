"""Detached approved Coumarine marina station geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="57a69aac556d05cd1387a893a1bdb659343c97da66d1692fcfd8c0e2e4a43b99"
SHOW="3ce3646e174d5a63292e7e39000076b2849ad281f0c1b27376bfcaa36ef274b0"
ROUTES={"S":("COUMARINE_MARINA",5042),"M":("COUMARINE_ESTACAO_ALTA",5040)}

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
    raw=Path(__file__).with_name("coumarine-marina-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw); o=g["ports_exactly_preserved"];v=g["actors_exactly_preserved"]
    need(g["id"]==5041 and g["native_and_art_extent"]==[19,15] and set(o)==ROUTES.keys() and
         [o[k]["target"] for k in ROUTES]==[5042,5040] and [o[k]["eid"] for k in ROUTES]==[1,2] and
         [o[k]["here"] for k in ROUTES]==[[[9,14],[9,13]],[[9,4],[9,5]]] and
         g["right_window_no_port"] and g["no_warp_or_callback_edit"] and g["perspective_not_metric"],
         "Wrong approved map or anchors")
    need([(i["eid"],i["xy"],i["cb"]) for i in v.values()]==[(2001,[5,7],"fly_hm"),(2002,[13,7],"diantha")],
         "Wrong approved actor roles")
    a={k:list(map(tuple,o[k]["here"])) for k in ROUTES}
    actors={tuple(x["xy"]) for x in v.values()}
    taken=actors|{z[0] for z in a.values()}
    need(len(taken)==4 and all(s in adj(t) for t,s in a.values()),"Wrong approach")
    mask={}
    for mode,n in (("native",184),("draft",148)):
        f=set(map(tuple,g["floor_"+mode]));mask[mode]=f
        need(len(f)==len(g["floor_"+mode])==n+4 and taken<=f and
             all(0<=x<19 and 0<=y<15 for x,y in f),"Floor drift")
        dry=f-taken; s,m=[a[k][1] for k in ROUTES]
        one,two=walk(dry,s),walk(dry,m)
        need(len(one)==len(two)==len(dry)==n and one[m]==two[s]==8,"Roundtrip drift")
        for p in actors:
            need([min(d[q] for q in adj(p) if q in d) for d in (one,two)]==[9,5],"Actor access drift")
    need(mask["native"]-mask["draft"]==set(map(tuple,g["draft_furniture_occupied_native_floor_cells"]))
         and mask["draft"]<=mask["native"],"Furniture mask drifts")
    return g,mask["native"]

def source(root,g,f):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_coumarine_rail as a
    import kalos_opening_terrain as t
    need(all(Path(q.__file__).resolve().is_relative_to(root) for q in (b,a,t)),"Wrong modules")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in c["maps"]}; key="COUMARINE_ESTACAO_MARINA"
    need(c["source"]==PIN and rows[5041]==g["source"]["catalog"] and rows[5041]["symbol"]==key,"Wrong registry")
    view=b.opening_layouts(coumarine_rail_mode=True);m=view[key];z=m["local_tile_slots"]
    need(len(z)==15 and all(len(row)==19 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and {(x,y) for y,row in enumerate(z) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==f,"Source floor drift")
    for k,(name,id_) in ROUTES.items():
        e=m["links"][name];back=view[name]["links"][key];p=g["ports_exactly_preserved"][k]
        need(rows[id_]["symbol"]==name and [e["trigger"],e["standing"]]==p["here"] and
             [back["trigger"],back["standing"]]==p["peer"],"Native seam drift")
    need([(eid,list(xy),cb) for eid,xy,_,cb in a.ACTIONS[key]]==
         [(p["eid"],p["xy"],p["cb"]) for p in g["actors_exactly_preserved"].values()],"Actor drift")
    need(a.MONORAIL[(key,"COUMARINE_ESTACAO_ALTA")]=="hill","Monorail direction drift")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(all(g["source"][k] in rb for k in ("board","fly","physical")),"Native boarding or Fly guard drift")

if __name__=="__main__":
    g,f=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g,f)
        print("KALOS_COUMARINE_MARINA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5041,preview_sha256=SHOW,dims=[19,15],connected=[184,148],steps=[8,8],contacts=[9,5],
           peers=[5042,5040],new_warps=0,events_changed=0,native=False,integrated=False)))
