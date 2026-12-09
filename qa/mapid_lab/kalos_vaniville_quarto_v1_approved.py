"""Pure QA for approved Vaniville bedroom; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "26fdac129626586808465f0f21c9907a074b22a63faa109ff11b96067f7c9432"
FIX = "b07e1a790b0a17185ee5611ddd14c79861c716ff5414f793392bc2f778b72fde"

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
    raw=Path(__file__).with_name("vaniville-quarto-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved room geometry")
    g=json.loads(raw)
    need(g["id"]==5000 and g["sha"]==SHOW and g["faces_identical"] and len(set(g["art_sha"]))==2,
         "Wrong bedroom preview or staircase")
    shape=g["layout"]
    need(len(shape)==6 and all(len(row)==9 for row in shape) and shape[2][4]=="S","Changed bedroom estate")
    need(g["source_stairs"]==[1270,1271,1287],"Wrong Kanto stairs")
    floor=walk(shape)
    need(len(floor)==len(dist(floor,(2,1)))==19,"Room no longer fully reachable")
    need(dist(floor,(2,1)).get((3,2))==dist(floor,(3,2)).get((2,1))==2,"Changed stair path")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    obj="HEAD:data/regions/kalos/opening-original-layouts.json"
    actual=subprocess.check_output(["git","-C",str(root),"rev-parse",obj],text=True).strip()
    need(actual=="b7aa78a0baf540ac9beab31f2bacbc970c342b04","Wrong pinned layout blob")
    raw=subprocess.check_output(["git","-C",str(root),"cat-file","blob",actual])
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    m={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [m[i] for i in (5000,5001,5002)]==["QUARTO","TERREO","VANIVILLE"],"Wrong map owners")
    s=json.loads(raw);room=s["QUARTO"];ground=s["TERREO"]
    need(room["new_game_spawn"]==[2,1] and room["expected_walls"]==g["layout"]
         and room["sheet_role"]=="Interior general","Changed original geometry")
    need(room["links"]=={"TERREO":{"standing":[3,2],"trigger":[4,2]}} and
         ground["links"]["QUARTO"]=={"standing":[3,2],"trigger":[3,1]},"Broken roundtrip")
    need([room["local_tile_slots"][y][x] for x,y in ((4,1),(5,1),(4,2))]==g["source_stairs"],"Moved stair art")
    need(dist(walk(ground["expected_walls"]),(3,2))[(5,4)]==4,"Lost onward route")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_VANIVILLE_QUARTO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5000,sha256=SHOW,dimensions=[9,6],reachable=19,stairs_each_way=2,peer=5001,
            decor_variants=2,mirror_event=False,events_changed=0,native=False)))
