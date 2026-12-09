"""Detached Tower terrace geometry. Source profiles only, no gameplay or pictures."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="640a77b7beaeefff05b5b4e52894107fd3f6595fc9422caedb31cc4312db7a20"
SHOW="18441d7951376f71a961dd2636d55340330eec85f4641fb27278b6e328eb38ad"
COL="f1df6b0b4bbb2ca1955292a705a7ef255e0994c7c1209fc254106f98221b6041"
TERRACE="TORRE_MESTRA_TERRACO"
UPPER="TORRE_MESTRA_SUPERIOR"

def need(ok,msg):
    if not ok:raise ValueError(msg)

def near(p):
    x,y=p
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def walk(start,dry):
    q=deque([start]);d={start:0}
    need(start in dry,"blocked origin")
    while q:
        for p in near(d0:=q.popleft()):
            if p in dry and p not in d:d[p]=d[d0]+1;q.append(p)
    return d

def verify(a):
    need((a["private"],a["id"],a["dims"])==(True,5151,[50,34]),"wrong approved draft")
    p=a["port"]
    need(tuple(p[k] for k in ("event","target","trigger","standing","landing","reverse_trigger","draft_trigger","draft_standing"))==
         (1,5150,[12,16],[12,15],[8,2],[8,1],[25,33],[25,31]),"unique port drift")
    dry={tuple(q) for q in a["cells"]};s=(25,31);d=walk(s,dry)
    need(d.keys()==dry and len(dry)==len(a["cells"])==452 and
         all(0<x<49 and 0<y<33 for x,y in dry),"walkable component or rim changed")
    box=lambda a,b,c,e:{(x,y) for x in range(a,c+1) for y in range(b,e+1)}
    model=set.union(*(box(*r) for r in ((11,9,13,16),(6,6,19,11),(9,4,16,8))))
    model-=set.union(*(box(*r) for r in ((2,2,22,3),(2,4,5,13),(20,4,22,13),(3,13,10,14),(14,13,21,14))))
    blocked=model-{(12,5),(12,16)}
    source_path=walk((12,15),blocked)
    need(source_path.keys()==blocked and len(source_path)==113 and
         min(source_path[q] for q in near((12,5)) if q in source_path)==9,"source model approach drift")
    need(dry<={(2*x+i,2*y+j) for x,y in model for i in range(2) for j in range(2)},"draft outside source outline")
    adjacent=set(near((25,11)))&dry
    need(min(d[p] for p in adjacent)==min(walk(p,dry)[s] for p in adjacent)==19,"Korrina contact drift")
    need(not adjacent&walk(s,{p for p in dry if p[1]!=28}).keys(),"stair bypass")

def source(path):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_tower_mega as m
    need(all(Path(x.__file__).resolve().is_relative_to(path) for x in (b,m)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={x["id"]:x for x in cat["maps"]}
    need(cat["source"]==PIN and rows[5151]["symbol"]==TERRACE and rows[5151]["geometry_sha256"]==GEOM and
         rows[5150]["symbol"]==UPPER,"registry drift")
    base=b.opening_layouts(shalour_tower_mode=True)
    profile=b.opening_layouts(tower_mega_mode=True)
    need(TERRACE not in base and UPPER not in base,"terrace in early profile")
    terrace=profile[TERRACE];o=terrace["links"].get(UPPER);p=profile[UPPER]["links"].get(TERRACE)
    need(set(terrace["links"])=={UPPER} and len(terrace["local_tile_slots"])==17 and
         all(len(y)==25 for y in terrace["local_tile_slots"]),"native footprint or extra link")
    need([o["trigger"],o["standing"]]==[[12,16],[12,15]] and
         [p["trigger"],p["standing"]]==[[8,1],[8,2]],"pinned profile coordinates shifted")
    source_text=Path(m.__file__).read_text()
    need(m.GATE==("TORRE_MESTRA_TERREO",UPPER) and "BlueKalosTowerMega.stairs_open?" in source_text and
         '(1801, (12, 5), "KALOS_MEGA_KORRINA", "korrina")' in source_text,"stair scope or Korrina ownership drift")

if __name__=="__main__":
    data=Path(__file__).with_name("terraco-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==COL,"wrong approved draft snapshot")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_TERRACO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5151,preview_sha256=SHOW,reachable=452,logical=113,dry_each_way=19,return_to=5150,
            mega_activated=False,altered_events=0,native=False,published=False),sort_keys=True))
