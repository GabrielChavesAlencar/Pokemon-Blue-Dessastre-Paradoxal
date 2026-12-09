"""Check Anistar's approved city geometry without mounting game content."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="d8cd9b83551e30a1826bd070ec826d75f03050a2453b84326d22df125567f88d"
COL="0eee3a43fa65d20936b07653937cb96ac854b61a083f17f253ca9ae0047fc6dd"
CITY="ANISTAR"
PORTS=(
 (5029,"CENTRO_POKEMON_ANISTAR",(11,9),(11,10),(9,11),(9,10),(38,48),(38,49)),
 (5013,"ANISTAR_GINASIO",(23,8),(23,9),(13,18),(13,17),(60,25),(60,26)),
 (5015,"ANISTAR_RELOGIO",(17,24),(17,23),(15,0),(15,1),(46,65),(46,64)),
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
    raw=Path(__file__).with_name("anistar-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(pair) for pair in doc["model"]}
    triggers={p[-2] for p in PORTS}
    stops=[p[-1] for p in PORTS]
    need(doc["size"]==[76,66] and len(tiles)==len(doc["model"])==624 and triggers<=tiles,"extent or contact drift")
    need({(x,y) for x,y in tiles if not (0<x<75 and 0<y<65)}=={(46,65)},"unexpected boundary opening")
    need((25,50) not in tiles,"guide contact blocked geometry no longer preserved")
    matrix={a:dist(a,tiles-triggers) for a in stops}
    for (a,b),d in zip(combinations(stops,2),[47,23,52]):
        need(matrix[a].get(b)==matrix[b].get(a)==d,"walkable distance changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_anistar as a
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,a)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and owners[5012]==CITY and all(owners[i]==k for i,k,*_ in PORTS),"map ownership")
    view=b.opening_layouts(anistar_mode=True)
    here=view[CITY]
    need(set(here["links"])=={x[1] for x in PORTS},"unexpected contact in isolated Anistar")
    need(len(here["local_tile_slots"])==25 and all(len(row)==35 for row in here["local_tile_slots"]),"wrong source shape")
    def shape(link):return tuple(link["trigger"]),tuple(link["standing"])
    for eid,(_,key,x,y,c,d,*_) in enumerate(PORTS,1):
        need(here["links"][key]["event"]==eid and shape(here["links"][key])==(x,y) and shape(view[key]["links"][CITY])==(c,d),
             f"original contact changed: {key}")
    need(a.GATE==("ANISTAR_GINASIO","ANISTAR_OLYMPIA"),"arena gate ownership drift")
    pg=b.event_page(warp=(5014,10,13),touch=True)
    a.gate(pg)
    c,w,*_=pg.attrs["@list"]
    need(c.attrs["@parameters"]==[12,b"BlueKalosAnistar.arena_open?"] and w.attrs["@code"]==201 and w.attrs["@indent"]==1,
         "original gate changed")
    need('(4001, (9, 12), "ANISTAR_TOWN_GUIDE", "guide")' in Path(a.__file__).read_text(),"guide drift")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_ANISTAR_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5012,preview_sha256=SHOW,walkable=624,dry_pairs=3,contacts=3,center=5029,gym=5013,sundial=5015,
            original_arena_gate=True,events_changed=0,native=False,published=False),sort_keys=True))
