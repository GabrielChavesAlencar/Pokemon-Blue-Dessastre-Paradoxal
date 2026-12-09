"""Check the approved Terrace outline geometry without changing native access."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="33c35b41d86b333460e853e3a3ffb5afe839eaad317684f9db591070ddee3dbb"
COL="3dc6d431ddc3d400d5db139c531d8f1b9e2fa9135c96538c9601a32cd960b965"
TERRACE="VITORIA_RUINAS"
FIRST="VITORIA_ENTRADA"
UPPER="VITORIA_GALERIA_ALTA"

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
    raw=Path(__file__).with_name("terraco-antigo-v2-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(p) for p in doc["dry"]}
    s,e=(8,37),(51,37)
    need(doc["dims"]==[71,59] and len(tiles)==len(doc["dry"])==201,"wrong review geometry")
    need(all(0<x<70 and 0<y<58 for x,y in tiles) and not ({(7,37),(52,37)} & tiles),"new opening or border")
    a,b=dist(s,tiles),dist(e,tiles)
    need(a.get(e)==b.get(s)==43,"path changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_victory_road as v
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,v)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and [owners[i] for i in (5164,5161,5162)]==[TERRACE,FIRST,UPPER],"map ownership")
    early=b.opening_layouts(final_routes_mode=True)
    need(TERRACE not in early,"terrace in early profile")
    view=b.opening_layouts(victory_road_mode=True)
    t=view[TERRACE]
    need(set(t["links"])=={FIRST,UPPER} and len(t["local_tile_slots"])==23 and
         all(len(row)==35 for row in t["local_tile_slots"]),"wrong source shape or extra exit")
    numbering={k:port.get("event",i) for i,(k,port) in enumerate(sorted(t["links"].items()),1)}
    def shape(a):return tuple(a["trigger"]),tuple(a["standing"])
    for eid,key,x,y,c,d in [(1,FIRST,(7,22),(7,21),(23,2),(23,3)),(2,UPPER,(28,2),(28,3),(7,20),(7,19))]:
        need(numbering[key]==eid and shape(t["links"][key])==(x,y) and shape(view[key]["links"][TERRACE])==(c,d),
             f"original contact changed: {key}")
    need(v.GATES[(TERRACE,UPPER)][0]=="upper" and (UPPER,TERRACE) not in v.GATES,"rival gate direction changed")
    pg=b.event_page(warp=(5162,7,19),touch=True)
    v.gate(pg,"upper")
    guard,warp,*_=pg.attrs["@list"]
    need(guard.attrs["@parameters"]==[12,b"BlueKalosVictoryRoad.upper_open?"] and
         warp.attrs["@code"]==201 and warp.attrs["@indent"]==1,"original conditional transfer changed")
    py=Path(v.__file__).read_text()
    need(all(x in py for x in ("VICTORY_RANGER_HEAL","VICTORY_RIVAL","VICTORY_RUINS_SIGN")),"original contact drift")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_TERRACO_ANTIGO_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5164,preview_sha256=SHOW,walkable=201,dry_each_way=43,contacts=2,echoes=5161,upper=5162,
            upper_rival_gate=True,events_changed=0,native=False,published=False),sort_keys=True))
