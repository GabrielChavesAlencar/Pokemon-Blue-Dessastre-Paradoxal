"""Check Dendemille V1 geometry and existing gates without mounting the game."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="f7fa0fa74fea4edd75f1e4c58b8f531c9d54a5c5dd42f6c55d51900971c6a42c"
COL="668fa16a7ce5f4d48f16d463762742beed0d7c644ae0228ed9c73b6c8194057e"
TOWN="DENDEMILLE"
PORTS=(
 (5124,"R15",(0,13),(1,13),(36,9),(35,9),(0,44),(1,44)),
 (5031,"CENTRO_POKEMON_DENDEMILLE",(12,8),(12,9),(9,11),(9,10),(7,57),(7,58)),
 (5024,"CASA_GOLPES_DENDEMILLE",(23,9),(23,10),(8,11),(8,10),(27,42),(27,43)),
 (5052,"FROST_ENTRADA",(20,0),(20,1),(6,20),(6,19),(23,0),(23,1)),
 (5126,"R17_PORTAO",(34,17),(33,17),(0,13),(1,13),(43,71),(42,71)),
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
    raw=Path(__file__).with_name("dendemille-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(pair) for pair in doc["dry"]}
    triggers={p[-2] for p in PORTS}
    stops=[p[-1] for p in PORTS]
    need(doc["dim"]==[44,80] and len(tiles)==len(doc["dry"])==750 and triggers<=tiles,"extent or contact drift")
    need({(x,y) for x,y in tiles if not (0<x<43 and 0<y<79)}=={(0,44),(23,0),(43,71)},
         "unexpected boundary opening")
    need(not ({(10,61),(12,43),(21,11),(39,72)} & tiles),"actor positions bypassed")
    matrix={a:dist(a,tiles-triggers) for a in stops}
    for (a,b),d in zip(combinations(stops,2),[34,27,71,68,37,81,48,46,55,101]):
        need(matrix[a].get(b)==matrix[b].get(a)==d,"walkable distance changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_dendemille as town
    import kalos_frost_cavern as frost
    import kalos_route17_trail as trail
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,town,frost,trail)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and owners[5046]==TOWN and all(owners[i]==k for i,k,*_ in PORTS),"map ownership")
    for flag,count in [("dendemille_mode",3),("frost_cavern_mode",4),("route17_trail_mode",5)]:
        view=b.opening_layouts(**{flag:True})
        here=view[TOWN]
        need(set(here["links"])=={x[1] for x in PORTS[:count]},f"premature link in {flag}")
    need(len(here["local_tile_slots"])==25 and all(len(row)==35 for row in here["local_tile_slots"]),"wrong source shape")
    numbering={k:port.get("event",i) for i,(k,port) in enumerate(sorted(here["links"].items()),1)}
    def shape(a):return tuple(a["trigger"]),tuple(a["standing"])
    for eid,(_,key,x,y,c,d,*_) in enumerate(PORTS,1):
        need(numbering[key]==eid and shape(here["links"][key])==(x,y) and shape(view[key]["links"][TOWN])==(c,d),
             f"original contact changed: {key}")
    need(town.GATE==("R15",TOWN) and frost.GATE==(TOWN,"FROST_ENTRADA") and trail.GATE==(TOWN,"R17_PORTAO"),
         "guard ownership drift")
    guards=((town.gate,b"BlueKalosDendemille.open?"),(frost.gate,b"BlueKalosFrostCavern.open?"),
            (trail.gate,b"BlueKalosRoute17Trail.open?"))
    for apply,pred in guards:
        pg=b.event_page(warp=(5046,1,13),touch=True)
        apply(pg)
        c,w,*_=pg.attrs["@list"]
        need(c.attrs["@parameters"]==[12,pred] and w.attrs["@code"]==201 and w.attrs["@indent"]==1,
             "original conditional transfer changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_DENDEMILLE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5046,preview_sha256=SHOW,walkable=750,dry_pairs=10,contacts=5,center=5031,frost=5052,route17=5126,
            original_gates=3,events_changed=0,native=False,published=False),sort_keys=True))
