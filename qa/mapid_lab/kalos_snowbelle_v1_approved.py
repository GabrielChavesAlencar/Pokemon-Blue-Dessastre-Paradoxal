"""Check Snowbelle V1 geometry and existing gates without mounting the game."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="be280256afe3f76b072998784d6c9e7b679cc2761732478c3928b07226259b62"
COL="fb777cc861b2282d899fd6d249339098a38521824a67c5594fb8de0308151d94"
TOWN="SNOWBELLE"
PORTS=(
 (5129,"R19",(36,13),(35,13),(0,16),(1,16),(74,28),(73,28)),
 (5033,"CENTRO_POKEMON_SNOWBELLE",(10,9),(10,10),(9,11),(9,10),(54,26),(54,27)),
 (5130,"R20",(15,24),(15,23),(23,0),(23,1),(0,48),(1,48)),
 (5145,"SNOWBELLE_GINASIO",(21,8),(21,9),(13,19),(13,18),(37,23),(37,24)),
 (5131,"R21",(0,15),(1,15),(34,11),(33,11),(0,17),(1,17)),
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
    raw=Path(__file__).with_name("snowbelle-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(pair) for pair in doc["dry"]}
    triggers={p[-2] for p in PORTS}
    stops=[p[-1] for p in PORTS]
    need(doc["dims"]==[75,55] and len(tiles)==len(doc["dry"])==646 and triggers<=tiles,"extent or contact drift")
    need({(x,y) for x,y in tiles if not (0<x<74 and 0<y<54)}=={(74,28),(0,48),(0,17)},
         "unexpected boundary opening")
    need(not ({(48,27),(26,30),(26,44),(12,16),(15,17)} & tiles),"actor positions bypassed")
    matrix={a:dist(a,tiles-triggers) for a in stops}
    for (a,b),d in zip(combinations(stops,2),[20,98,40,83,80,20,63,88,81,43]):
        need(matrix[a].get(b)==matrix[b].get(a)==d,"walkable distance changed")


def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_pokemon_village as village
    import kalos_snowbelle_gym as gym
    import kalos_final_routes as final
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,village,gym,final)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and owners[5142]==TOWN and all(owners[i]==k for i,k,*_ in PORTS),"map ownership")
    for flag,count in [("snowbelle_approach_mode",2),("pokemon_village_mode",3),("snowbelle_gym_mode",4),("final_routes_mode",5)]:
        view=b.opening_layouts(**{flag:True})
        here=view[TOWN]
        need(set(here["links"])=={x[1] for x in PORTS[:count]},f"premature link in {flag}")
    need(len(here["local_tile_slots"])==25 and all(len(row)==37 for row in here["local_tile_slots"]),"wrong source shape")
    numbering={k:port.get("event",i) for i,(k,port) in enumerate(sorted(here["links"].items()),1)}
    def shape(a):return tuple(a["trigger"]),tuple(a["standing"])
    for eid,(_,key,x,y,c,d,*_) in enumerate(PORTS,1):
        need(numbering[key]==eid and shape(here["links"][key])==(x,y) and shape(view[key]["links"][TOWN])==(c,d),
             f"original contact changed: {key}")
    need((TOWN,"R20") in village.EDGES and gym.GATES[(TOWN,"SNOWBELLE_GINASIO")][0]=="gym"
         and (TOWN,"R21") in final.INBOUND_GATES,"guard ownership drift")
    for apply,pred in [(lambda pg:gym.gate(pg,"gym"),b"BlueKalosSnowbelleGym.gym_open?"),
                       (final.gate,b"BlueKalosFinalRoutes.open?")]:
        pg=b.event_page(warp=(5142,35,13),touch=True)
        apply(pg)
        c,w,*_=pg.attrs["@list"]
        need(c.attrs["@parameters"]==[12,pred] and w.attrs["@code"]==201 and w.attrs["@indent"]==1,
             "original conditional transfer changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_SNOWBELLE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5142,preview_sha256=SHOW,walkable=646,dry_pairs=10,contacts=5,center=5033,gym=5145,
            original_gates=2,events_changed=0,native=False,published=False),sort_keys=True))
