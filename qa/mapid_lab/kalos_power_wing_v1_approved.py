"""Detached approved Power Plant wing geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="04e74fd4d8b329e1445bb80b72d43a3a3fe03d27b8a8cb096bb801008f210ddb"
SHOW="1d579b0fab61549a7b5265d5c1d2027ee68ccf1cacaf5393165cd7a88f6fecab"
ROUTES={"P":("USINA_ENTRADA",5158),"G":("USINA_GERADOR",5159)}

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
    raw=Path(__file__).with_name("power-wing-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw);p=g["ports"];act=g["actors"]
    need(g["map"]==5157 and g["original_extent"]==[25,19] and g["proposal_extent"]==[40,40] and
         g["draft_floor_bounds"]==[33,37] and g["mirror_reference_not_pixels"] and set(p)==ROUTES.keys() and
         [(p[k]["event"],p[k]["peer"]) for k in ROUTES]==[(1,5158),(2,5159)] and
         [p[k]["art"] for k in ROUTES]==[[[10,39],[10,38]],[[29,3],[29,4]]] and
         [(a[0],a[2]) for a in act.values()]==[(2601,[16,9]),(2602,[20,5])],"Wrong scope")
    result={}
    for key,mode,actor_i,dims,count,length in (("native_floor","source",2,[25,19],140,28),
                                                  ("draft_floor","art",3,[40,40],475,53)):
        w,h=dims;f=set(map(tuple,g[key]));result[key]=f
        a,b=[list(map(tuple,p[k][mode])) for k in ROUTES]
        actors={k:tuple(v[actor_i]) for k,v in act.items()}
        banned={a[0],b[0],*actors.values()}
        need(len(f)==len(g[key])==count+4 and len(banned)==4 and banned<=f and
             all(0<=x<w and 0<=y<h for x,y in f),"Floor drift")
        u,v=walk(f-banned,a[1]),walk(f-banned,b[1])
        need(len(u)==len(v)==count and u[b[1]]==v[a[1]]==length,"Route drift")
        for k,at in actors.items():
            check=g["metrics"]["native" if mode=="source" else "proposal"]["distance_to_roles"][k]
            need([min(o[n] for n in adj(at) if n in o) for o in (u,v)]==check,"Contact drift")
        if mode=="art":
            need(b[1] not in walk({(x,y) for x,y in f-banned if y!=23},a[1]),"Central bypass")
    return g,result["native_floor"]

def source(root,g,f):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_power_plant as a
    import kalos_power_generator as gen
    import kalos_opening_terrain as t
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,a,gen,t)),"Wrong modules")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]};key="USINA_CORREDOR"
    need(reg["source"]==PIN and rows[5157]==g["pin"]["registry"] and rows[5157]["symbol"]==key,"Wrong registry")
    baseline=b.opening_layouts(power_plant_mode=True)
    v=b.opening_layouts(power_generator_mode=True);m=v[key];z=m["local_tile_slots"]
    need(len(z)==19 and all(len(row)==25 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and set(baseline[key]["links"])=={"USINA_ENTRADA"} and
         {(x,y) for y,row in enumerate(z) for x,e in enumerate(row) if e==t.INDOOR["floor"]}==f,"Source floor/mode drift")
    for k,(symbol,id_) in ROUTES.items():
        e=m["links"][symbol];back=v[symbol]["links"][key];o=g["ports"][k]
        need(rows[id_]["symbol"]==symbol and [e["trigger"],e["standing"]]==o["source"]
             and [back["trigger"],back["standing"]]==o["peer_source"],"Native seam drift")
    need([(e,list(xy),cb) for e,xy,_,cb in a.ACTIONS[key]]==
         [(2601,[16,9],"battle(:corridor)"),(2602,[20,5],"crisis_panel")] and
         gen.GATES[(key,"USINA_GERADOR")][0]=="generator","Wrong native actors or gates")
    need(g["pin"]["pGen"] in (Path(gen.__file__).parent/gen.RUNTIME).read_text(encoding="utf-8"),
         "Native generator gate drift")

if __name__=="__main__":
    g,f=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g,f)
        print("KALOS_POWER_WING_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
          map=5157,preview_sha256=SHOW,native_dims=[25,19],draft_dims=[40,40],connected=[140,475],
          steps=[28,53],peers=[5158,5159],generator_profile_only=True,new_warps=0,events_changed=0,
          native=False,integrated=False)))
