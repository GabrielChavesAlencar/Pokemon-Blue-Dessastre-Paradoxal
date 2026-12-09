"""Pure QA for approved Vaniville ground floor; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "b4ebff381eeb4e8bfecd950a41f39c7fd1eb9c7697081016ce5a38877c687e96"
FIX = "e221a796eb3a21a0b95317e453f47373c7500a6c3d9fe086d48802839977339b"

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

def walk(layout):
    return {(x,y) for y,row in enumerate(layout) for x,v in enumerate(row) if v=="."}

def geometry():
    raw=Path(__file__).with_name("vaniville-terreo-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved geometry")
    g=json.loads(raw)
    need(g["map"]==5001 and g["sha"]==SHOW and len(g["topology"])==7 and
         all(len(r)==11 for r in g["topology"]),"Wrong house preview")
    floor=walk(g["topology"]); mom=(5,3);a,b=(3,2),(5,4)
    need(mom in floor and len(floor)==39 and (3,1) not in floor and (5,5) not in floor,"Changed contacts")
    present=floor-{mom}
    need(len(dist(present,a))==38 and dist(present,a)[b]==dist(present,b)[a]==6
         and dist(floor,a)[b]==dist(floor,b)[a]==4,"Changed stair to door traversal")
    need(dist(present,a)[(5,2)]==dist(present,(5,2))[a]==2 and b==(mom[0],mom[1]+1),
         "Cannot approach Mom")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    def original(location,sha):
        actual=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD:"+location],text=True).strip()
        need(actual==sha,"Wrong source blob: "+location)
        return subprocess.check_output(["git","-C",str(root),"cat-file","blob",actual])
    lay,story=g["source_blobs"]
    data=json.loads(original("data/regions/kalos/opening-original-layouts.json",lay))
    code=original("scripts/regions/kalos_opening_story_events.py",story)
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [owners[k] for k in (5000,5001,5002)]==["QUARTO","TERREO","VANIVILLE"],"Wrong owners")
    m=data["TERREO"]
    need(m["expected_walls"]==g["topology"] and m["new_game_spawn"] is None,"Changed original geometry")
    need(set(m["links"])=={"QUARTO","VANIVILLE"},"Extra ground floor transfer")
    for peer,port in g["portals"].items():
        need(m["links"][peer]=={k:port[k] for k in ("trigger","standing")} and
             data[peer]["links"]["TERREO"]=={k:port["peer_"+k] for k in ("trigger","standing")},"Changed transfer")
    need(all(m["local_tile_slots"][y][x]==tile for x,y,tile in g["stair_art"]+g["exit_art"]),
         "Stair or door moved")
    need(b'"TERREO": ((101, "KALOS_MOTHER", (5, 3), "mother"),),' in code and
         b'BlueKalosOpening.{callback}' in code,"Changed original Mom event")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_VANIVILLE_TERREO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5001,sha256=SHOW,dimensions=[11,7],dry=[39,38],stair_to_door=[4,6],mom=101,
           peers=[5000,5002],events_changed=0,native=False)))
