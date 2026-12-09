"""Detached check of the approved Couriway V2 and the unchanged source links."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="2a18b23cbde946f60e1b0c58a63b55500549fc24763d977d35245e20f734a06c"
COL="a7c2a2356056ab83fbb31b95679572f3cd605889caa43ff24e4726acbcc23775"
TOWN="COURIWAY"
PORTS=(
 (5128,"R18",(13,0),(13,1),(25,26),(25,25),(12,0),(12,1)),
 (5030,"CENTRO_POKEMON_COURIWAY",(9,8),(9,9),(9,11),(9,10),(19,22),(19,23)),
 (5129,"R19",(16,24),(16,23),(25,0),(25,1),(25,67),(25,66)),
)

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def dist(start,floor):
    need(start in floor,"blocked starting tile")
    q=deque([start])
    d={start:0}
    while q:
        x,y=p=q.popleft()
        for k in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if k in floor and k not in d:
                d[k]=d[p]+1
                q.append(k)
    return d

def geometry():
    raw=Path(__file__).with_name("couriway-v2-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(pair) for pair in doc["dry"]}
    triggers={p[-2] for p in PORTS}
    stops=[p[-1] for p in PORTS]
    need(doc["dims"]==[73,68] and len(tiles)==len(doc["dry"])==562 and triggers<=tiles,"extent or contact drift")
    need({(x,y) for x,y in tiles if not (0<x<72 and 0<y<67)}=={(12,0),(25,67)},"unexpected boundary opening")
    need(not ({(39,18),(37,39),(25,63)} & tiles),"actor tile bypassed")
    matrix={a:dist(a,tiles-triggers) for a in stops}
    for (a,b),d in zip(combinations(stops,2),[31,78,49]):
        need(matrix[a].get(b)==matrix[b].get(a)==d,"walkable distance changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_couriway as town
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,town)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and owners[5043]==TOWN and all(owners[i]==k for i,k,*_ in PORTS),"map ownership")
    for flag,count in [("couriway_mode",2),("snowbelle_approach_mode",3)]:
        view=b.opening_layouts(**{flag:True})
        here=view[TOWN]
        need(set(here["links"])=={x[1] for x in PORTS[:count]},f"premature or extra link in {flag}")
    need(len(here["local_tile_slots"])==25 and all(len(row)==35 for row in here["local_tile_slots"]),"source shape")
    numbering={k:port.get("event",i) for i,(k,port) in enumerate(sorted(here["links"].items()),1)}
    def shape(a):return tuple(a["trigger"]),tuple(a["standing"])
    for eid,(_,key,x,y,c,d,*_) in enumerate(PORTS,1):
        need(numbering[key]==eid and shape(here["links"][key])==(x,y) and shape(view[key]["links"][TOWN])==(c,d),
             f"original contact changed: {key}")
    need('(4501, (25, 8), "COURIWAY_STATION_ATTENDANT", "station")' in Path(town.__file__).read_text(),
         "station attendant identity changed")
    ruby=(root/"scripts/regions/KalosCouriway.rb").read_text()
    station=re.search(r"(?ms)^  def self\.station\n(.*?)^  end$",ruby)
    need(station is not None and all(x in station[1] for x in ("couriway_tm89_received",":UTURN","pbReceiveItem(:TM89)"))
         and not re.search(r"(?i)warp|transfer|teleport",station[1]),"station must not become railway transit")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_COURIWAY_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5043,preview_sha256=SHOW,walkable=562,dry_pairs=3,steps=[31,49,78],center=5030,rail_transfer=False,
            r19_early=False,events_changed=0,native=False,published=False),sort_keys=True))
