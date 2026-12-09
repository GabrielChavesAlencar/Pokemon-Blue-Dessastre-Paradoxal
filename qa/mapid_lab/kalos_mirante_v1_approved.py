"""Verify the accepted Summit draft and the unchanged League gate."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="d9479b5bb623f61604d0ab9e992793b32c089953797e6281743a4979908bfa08"
COL="60132d00799dc4a07137a23aa063160acb62517f378c82d615e1a1c6e2321c9c"
SUMMIT="VITORIA_MIRANTE"
UPPER="VITORIA_GALERIA_ALTA"
LOBBY="LIGA_KALOS_VESTIBULO"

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
    raw=Path(__file__).with_name("mirante-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(p) for p in doc["dry"]}
    base={tuple(p) for p in doc["raw"]}
    proj={(2*x+i,2*y+j) for x,y in base for i in (0,1) for j in (0,1)}
    need(doc["dims"]==[54,34] and len(base)==130 and len(tiles)==520 and
         tiles==(proj|{(27,32)})-{(27,33),(27,6),(27,12)},"wrong projected geometry")
    need(all(0<x<53 and 0<y<33 for x,y in tiles),"new border opening")
    need(dist((27,32),tiles).get((27,8))==dist((27,8),tiles).get((27,32))==26,"approach changed")
    need(dist((13,15),base-{(13,6)}).get((13,4))==13 and (13,3) not in base,"closed original entrance changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_victory_road as v
    import kalos_league_entry as l
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,v,l)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and [owners[i] for i in (5163,5162,5086)]==[SUMMIT,UPPER,LOBBY],"map ownership")
    initial=b.opening_layouts(victory_road_mode=True)
    need(set(initial[SUMMIT]["links"])=={UPPER} and LOBBY not in initial,"league opens early")
    view=b.opening_layouts(league_entry_mode=True)
    t=view[SUMMIT]
    need(set(t["links"])=={UPPER,LOBBY} and len(t["local_tile_slots"])==17 and
         all(len(row)==27 for row in t["local_tile_slots"]),"wrong source shape or extra exit")
    numbering={k:port.get("event",i) for i,(k,port) in enumerate(sorted(t["links"].items()),1)}
    def shape(a):return tuple(a["trigger"]),tuple(a["standing"])
    for eid,key,x,y,c,d in [(1,UPPER,(13,16),(13,15),(25,2),(25,3)),(2,LOBBY,(13,3),(13,4),(14,19),(14,18))]:
        need(numbering[key]==eid and shape(t["links"][key])==(x,y) and shape(view[key]["links"][SUMMIT])==(c,d),
             f"original contact changed: {key}")
    need(l.GATES[(SUMMIT,LOBBY)][0]=="lobby" and (LOBBY,SUMMIT) not in l.GATES,"League guard drift")
    pg=b.event_page(warp=(5086,14,18),touch=True)
    l.gate(pg,"lobby")
    guard,warp,*_=pg.attrs["@list"]
    need(guard.attrs["@parameters"]==[12,b"BlueKalosLeagueEntry.lobby_open?"] and
         warp.attrs["@code"]==201 and warp.attrs["@indent"]==1,"original conditional transfer changed")
    need('(5001, (13, 6), "VICTORY_CLOSED_LEAGUE_POST", "summit_post")' in Path(v.__file__).read_text(),
         "original sign changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_MIRANTE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5163,preview_sha256=SHOW,walkable=520,dry_each_way=26,base_return=5162,lobby=5086,
            league_early=False,events_changed=0,native=False,published=False),sort_keys=True))
