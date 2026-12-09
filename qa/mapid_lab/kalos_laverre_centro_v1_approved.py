"""Verify the approved Tree Plaza geometry and source gates without mounting it."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="5e09fa842626d06b30863655d783bd8a84c15002760db75ec7a4b4d8cb0a1f44"
COL="c10597713f472d8efb8f5e322f47a673f720486c33e53e39f4d4fa58ed388eb0"
PLAZA="LAVERRE_CENTRO"
PORTS=(
 (5076,"LAVERRE_ENTRADA",(17,24),(17,23),(12,0),(12,1),(38,63),(38,62)),
 (5075,"LAVERRE_CLUBE",(7,7),(7,8),(7,10),(7,9),(14,22),(14,23)),
 (5032,"CENTRO_POKEMON_LAVERRE",(26,7),(26,8),(9,11),(9,10),(49,60),(49,61)),
 (5077,"LAVERRE_GINASIO",(17,5),(17,6),(10,15),(10,14),(38,34),(38,35)),
 (5050,"FABRICA_POKEBOLAS_PATIO",(21,0),(21,1),(14,19),(14,18),(23,0),(23,1)),
 (5124,"R15",(34,13),(33,13),(0,13),(1,13),(67,60),(66,60)),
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
    raw=Path(__file__).with_name("laverre-centro-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(pair) for pair in doc["cells"]}
    triggers={p[-2] for p in PORTS}
    stops=[p[-1] for p in PORTS]
    need(doc["dims"]==[68,64] and len(tiles)==len(doc["cells"])==541 and triggers<=tiles,"extent or contact drift")
    need({(x,y) for x,y in tiles if not (0<x<67 and 0<y<63)}=={(38,63),(23,0),(67,60)},
         "unexpected boundary opening")
    need(not ({(30,45),(30,44),(16,26),(48,44)} & tiles),"obstacles or actors bypassed")
    matrix={a:dist(a,tiles-triggers) for a in stops}
    expected=[63,12,27,76,30,73,48,33,91,37,86,18,61,55,104]
    for (a,b),d in zip(combinations(stops,2),expected):
        need(matrix[a].get(b)==matrix[b].get(a)==d,"walkable distance changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_laverre_gym as gym
    import kalos_ball_factory as factory
    import kalos_autumn_routes as autumn
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,gym,factory,autumn)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and owners[5074]==PLAZA and all(owners[i]==k for i,k,*_ in PORTS),"map ownership")
    for flag,count in [("laverre_services_mode",3),("laverre_gym_mode",4),("ball_factory_mode",5),("autumn_routes_mode",6)]:
        view=b.opening_layouts(**{flag:True})
        here=view[PLAZA]
        need(set(here["links"])=={x[1] for x in PORTS[:count]},f"premature link in {flag}")
    need(len(here["local_tile_slots"])==25 and all(len(row)==35 for row in here["local_tile_slots"]),"source size changed")
    def shape(a):return tuple(a["trigger"]),tuple(a["standing"])
    for eid,(_,key,x,y,c,d,*_) in enumerate(PORTS,1):
        link=here["links"][key]
        need(link["event"]==eid and shape(link)==(x,y) and shape(view[key]["links"][PLAZA])==(c,d),
             f"original contact changed: {key}")
    need(gym.GATES[(PLAZA,PORTS[3][1])][0]=="gym" and factory.GATES[(PLAZA,PORTS[4][1])][0]=="factory"
         and (PLAZA,PORTS[5][1]) in autumn.GATED,"guard ownership drift")
    guards=((lambda p:gym.gate(p,"gym"),b"BlueKalosLaverreGym.gym_open?"),
            (lambda p:factory.gate(p,"factory"),b"BlueKalosBallFactory.factory_open?"),
            (autumn.gate,b"BlueKalosAutumnRoutes.open?"))
    for apply,pred in guards:
        pg=b.event_page(warp=(5074,17,23),touch=True)
        apply(pg)
        c,w,*_=pg.attrs["@list"]
        need(c.attrs["@parameters"]==[12,pred] and w.attrs["@code"]==201 and w.attrs["@indent"]==1,
             "original source conditional transfer was not generated")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_LAVERRE_CENTRO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5074,preview_sha256=SHOW,walkable=541,dry_pairs=15,contacts=6,center=5032,gym=5077,
            original_gates=3,events_changed=0,native=False,published=False),sort_keys=True))
