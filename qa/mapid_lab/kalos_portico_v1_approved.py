"""Detached check of the approved Portico V1 and the unchanged source links."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="6400ca4e11e7d6c559e6622a0d1d38681d4334a22b1ff0e82e574257809a5212"
COL="93d32501550ac33109f33d788ecdbfdf78bd062772a14726ea1f269598c4b703"
TOWN="PORTICO_R21_R22"
PORTS=(
 (5131,"R21",(11,16),(11,15),(11,0),(11,1),(22,33),(22,32)),
 (5132,"R22",(22,9),(21,9),(0,14),(1,14),(45,18),(44,18)),
 (5161,"VITORIA_ENTRADA",(11,2),(11,3),(12,22),(12,21),(22,4),(22,5)),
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
    raw=Path(__file__).with_name("portico-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(pair) for pair in doc["dry"]}
    triggers={p[-2] for p in PORTS}
    stops=[p[-1] for p in PORTS]
    need(doc["dims"]==[46,34] and len(tiles)==len(doc["dry"])==233 and triggers & tiles=={(22,33),(45,18)},"extent or contact drift")
    need({(x,y) for x,y in tiles if not (0<x<45 and 0<y<33)}=={(22,33),(45,18)},"unexpected boundary opening")
    need(not ({(23,8),(28,16),(22,3)} & tiles),"actor tile bypassed")
    matrix={a:dist(a,tiles-triggers) for a in stops}
    for (a,b),d in zip(combinations(stops,2),[36,27,35]):
        need(matrix[a].get(b)==matrix[b].get(a)==d,"walkable distance changed")


def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_final_routes as f
    import kalos_victory_road as v
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,f,v)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and owners[5108]==TOWN and all(owners[i]==k for i,k,*_ in PORTS),"map ownership")
    for flag,count in [("final_routes_mode",2),("victory_road_mode",3)]:
        view=b.opening_layouts(**{flag:True})
        here=view[TOWN]
        need(set(here["links"])=={x[1] for x in PORTS[:count]},f"premature or extra link in {flag}")
    need(len(here["local_tile_slots"])==17 and all(len(row)==23 for row in here["local_tile_slots"]),"source shape")
    numbering={k:port.get("event",i) for i,(k,port) in enumerate(sorted(here["links"].items()),1)}
    def shape(a):return tuple(a["trigger"]),tuple(a["standing"])
    for eid,(_,key,x,y,c,d,*_) in enumerate(PORTS,1):
        need(numbering[key]==eid and shape(here["links"][key])==(x,y) and shape(view[key]["links"][TOWN])==(c,d),
             f"original contact changed: {key}")
    need((TOWN,"R22") in f.INBOUND_GATES and ("R22",TOWN) not in f.INBOUND_GATES and
         v.GATES[(TOWN,"VITORIA_ENTRADA")][0]=="entry","wrong native guard ownership")
    for cb,pred in [(f.gate,b"BlueKalosFinalRoutes.open?"),(lambda pg:v.gate(pg,"entry"),b"BlueKalosVictoryRoad.entry_open?")]:
        pg=b.event_page(warp=(5108,11,15),touch=True)
        cb(pg)
        guard,warp,*_=pg.attrs["@list"]
        need(guard.attrs["@parameters"]==[12,pred] and warp.attrs["@code"]==201 and warp.attrs["@indent"]==1,
             "original conditional transfer changed")
    need("FINAL_PORTICO_CLOSED" in Path(f.__file__).read_text() and
         '(5001, (14, 8), "VICTORY_PORTICO_ROBBIE", "robbie")' in Path(v.__file__).read_text(),"sign or Robbie drift")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_PORTICO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5108,preview_sha256=SHOW,walkable=233,dry_pairs=3,steps=[36,27,35],routes=[5131,5132],
            north_target=5161,north_early=False,original_gates=2,events_changed=0,native=False,published=False),sort_keys=True))
