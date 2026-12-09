"""Pure QA for approved Glittering Cave gallery; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "bd94afae8ab70e5ad69c17d038990d2d2f9ee9d37cfbb309192d8e8d72799c2f"
FIX = "cd5266d8f55c7a73fe6a957a0c0f3464dbf366f7a37eb5fdad3827ad7547a6eb"

def need(test, message):
    if not test:
        raise ValueError(message)

def dist(points, start):
    need(start in points, "Blocked dry approach")
    found, q = {start: 0}, deque([start])
    while q:
        x,y = q.popleft()
        for p in ((x+1,y),(x-1,y),(x,y-1),(x,y+1)):
            if p in points and p not in found:
                found[p] = found[x,y]+1
                q.append(p)
    return found

def geometry():
    raw=Path(__file__).with_name("glittering-gallery-v3-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong fixture")
    g=json.loads(raw);p=g["proof"]
    need(g["sha"]==SHOW and p["id"]==5036 and p["native_size"]==[31,23] and p["proposed_size"]==[50,91],"Wrong preview")
    x,y,u,v=p["measured_guide_floor_bounds_px"]
    need((u-x,v-y)==(197,359) and abs((50/91)/(197/359)-1)<0.0013,"Changed guide aspect")
    tr,st=(tuple(q) for q in p["portals"]["R09"]["draft"])
    nr,ns=(tuple(q) for q in p["portals"]["Escavacao"]["draft"])
    floor={tuple(q) for q in g["floor"]}
    need(len(floor)==478 and all(0<=x<50 and 0<=y<91 for x,y in floor) and
         {q for q in floor if q[0] in (0,49) or q[1] in (0,90)}=={tr,nr},"Unexpected edge")
    dry=floor-{tr,nr}-{tuple(a["draft"]) for a in p["actors"].values()}
    a,b=dist(dry,st),dist(dry,ns)
    need(len(a)==len(b)==len(dry)==473 and a[ns]==b[st]==162,"Disconnected floor")
    need(len(p["blind_forks"])==3,"Changed branch count")
    for f in p["blind_forks"].values():
        d=dist(dry-{tuple(q) for q in f["mouth_cells"]},st)
        need(ns in d and tuple(f["dead_end"]) not in d,"False dead end")
    for k,event in p["actors"].items():
        x,y=event["draft"];adj={(x-1,y),(x+1,y),(x,y-1),(x,y+1)}&dry
        for name,r,start in (("R09",a,st),("escavacao",b,ns)):
            f=p["actors_path_both_directions"][k][name];q=tuple(f["tile"])
            need(q in adj and r[q]==min(r[w] for w in adj)==dist(dry,q)[start]==f["steps_per_direction"],"Broken event approach")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_glittering as f
    import kalos_opening_terrain as t
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,f,t)),"Wrong source module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in c["maps"]}
    key,depth,route="CINTILANTE_GALERIA","CINTILANTE_ESCAVACAO","R09"
    need(c["source"]==PIN and [owners[k] for k in (5036,5035,5116)]==[key,depth,route],"Wrong map owners")
    view=b.opening_layouts(glittering=True);lab=view[key];tab=lab["local_tile_slots"]
    need(len(tab)==23 and all(len(r)==31 for r in tab) and sum(v==t.INDOOR["floor"] for r in tab for v in r)==280,"Wrong native floor")
    need(set(lab["links"])=={depth,route} and f.GATE==(key,depth),"Wrong cave gate")
    for k,targ in ((route,"R09"),(depth,"Escavacao")):
        x=lab["links"][k]
        need([x["trigger"],x["standing"]]==g["proof"]["portals"][targ]["native"],"Moved actual entrance")
    for k,tr,st in ((depth,[10,20],[10,19]),(route,[17,0],[17,1])):
        x=view[k]["links"][key]
        need([x["trigger"],x["standing"]]==[tr,st],"Changed peer contact")
    need([[i,list(pos),name,cb] for i,pos,name,cb in f.NPCS[key]]==g["source"]["actors"],"Changed native events")
    code=(root/"scripts/regions"/f.RUNTIME).read_text()
    need(all(g["source"][k] in code for k in ("gate","find_rule")),"Changed lock or find receipts")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_GLITTERING_GALLERY_APPROVED_V3_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5036,sha256=SHOW,dimensions=[50,91],native_dimensions=[31,23],dry=[478,473],
           steps=162,blind_branches=3,peers=[5116,5035],new_warps=0,events_changed=0,native=False)))
