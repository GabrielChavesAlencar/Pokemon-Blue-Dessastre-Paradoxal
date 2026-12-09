"""Pure QA for approved Shabboneau castle; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "492ddb72bbb1fa8566513e87da83c416f9cb3eb5000b3fd72b7b7ef862cfc200"
FIX = "2ab68e5064173ac2ef390aa331972ac1fad99cb4dd94d074d4ace4bf93ee5af6"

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

def geometry():
    raw=Path(__file__).with_name("shabboneau-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved geometry")
    g=json.loads(raw)
    need(g["map"]==5139 and g["sha"]==SHOW and g["dims"]==[19,13],"Wrong preview")
    floor={tuple(q) for q in g["walk"]};tr,st,npc=(9,12),(9,11),(9,4)
    need(len(floor)==156 and {q for q in floor if q[0] in (0,18) or q[1] in (0,12)}=={tr},
         "Extra traversable edge")
    dry=floor-{tr,npc};d=dist(dry,st)
    need(len(d)==154 and d[(9,5)]==dist(dry,(9,5))[st]==6,"Changed path to keeper")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_opening_terrain as t
    import kalos_camphrier as west
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,t,west)),"Wrong source module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [owners[k] for k in (5139,5022)]==["SHABBONEAU","CAMPHRIER"],"Wrong owner")
    z=b.opening_layouts(camphrier=True);castle=z["SHABBONEAU"];town=z["CAMPHRIER"]
    floor={(x,y) for y,row in enumerate(castle["local_tile_slots"]) for x,v in enumerate(row) if v==t.INDOOR["floor"]}
    need(len(castle["local_tile_slots"])==13 and all(len(r)==19 for r in castle["local_tile_slots"]) and
         floor=={tuple(q) for q in g["walk"]},"Changed original walkability")
    need(castle["links"]=={"CAMPHRIER":{"trigger":[9,12],"standing":[9,11]}} and
         town["links"]["SHABBONEAU"]==g["port"]["peer_source"],"Changed door")
    need(west.NPCS["SHABBONEAU"]==((401,(9,4),"KALOS_SHABBONEAU_KEEPER","keeper"),),"Changed original keeper")
    code=(root/"scripts/regions"/west.RUNTIME).read_text()
    need(g["guards"] in code,"Changed progression guards")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_SHABBONEAU_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5139,sha256=SHOW,dimensions=[19,13],dry=[156,154],keeper=401,keeper_each_way=6,
           peer=5022,new_floors=0,events_changed=0,native=False)))
