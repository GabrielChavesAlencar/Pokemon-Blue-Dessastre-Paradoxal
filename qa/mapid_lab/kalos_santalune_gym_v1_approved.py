"""Pure QA for approved Santalune Gym; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "93cd613f34be523cf1267010cee2f73a9b9e04effc504ba71cb88ed74c5994cf"
FIX = "c2eaabcfb88ab7c4e09a8a4e50b4ef7bda95c4fd298bba91ac25ac3974ac38c1"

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
    raw=Path(__file__).with_name("santalune-gym-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved geometry")
    g=json.loads(raw)
    need(g["map"]==5010 and g["sha"]==SHOW and g["dims"]==[23,20] and g["stages"]==59,"Wrong gym preview")
    floor={tuple(q) for q in g["walk"]}; actors={tuple(d["pin"]) for d in g["actors"].values()}
    start=tuple(g["port"]["standing"]);threshold=tuple(g["port"]["trigger"])
    need(len(floor)==173 and actors<=floor and threshold==(11,19) and start==(11,18),"Geometry or transfer")
    need({(x,y) for x,y in floor if x in (0,22) or y in (0,19)}=={(10,19),(11,19),(12,19)},"Changed edge")
    dry=floor-actors-{threshold};c=dist(dry,start)
    need(len(c)==168,"Changed reachable area")
    for name,n in (("David",15),("Zachary",15),("Charlotte",11),("Viola",17)):
        a=g["actors"][name];x,y=a["pin"];q=tuple(a["nearest"])
        near={(x-1,y),(x+1,y),(x,y-1),(x,y+1)}&dry
        need(q in near and c[q]==min(c[t] for t in near)==dist(dry,q)[start]==n,"Changed trainer approach "+name)
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_terrain as t
    import kalos_opening_battle_data as b
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,t)),"Wrong source modules")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    m={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [m[i] for i in (5008,5010)]==["SANTALUNE","GINASIO"],"Wrong MapID owners")
    z=t.opening_extension();gym=z["GINASIO"];town=z["SANTALUNE"]
    walk={(x,y) for y,row in enumerate(gym["local_tile_slots"]) for x,v in enumerate(row) if v==t.INDOOR["floor"]}
    need(len(gym["local_tile_slots"])==20 and all(len(r)==23 for r in gym["local_tile_slots"]) and
         walk|{(11,19)}=={tuple(p) for p in g["walk"]},"Changed source gym geometry")
    p=gym["links"]["SANTALUNE"];q=town["links"]["GINASIO"]
    need(set(gym["links"])=={"SANTALUNE"} and (p["trigger"],p["standing"])==([11,19],[11,18]) and
         (q["trigger"],q["standing"])==([25,5],[25,6]),"Changed paired source door")
    actors={name:(i,tuple(pos)) for i,pos,name,*_ in b.TRAINERS["GINASIO"]}|{"Viola":b.VIOLA_EVENT}
    need(actors=={name:(a["event"],tuple(a["pin"])) for name,a in g["actors"].items()},"Changed source actors")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_SANTALUNE_GYM_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5010,sha256=SHOW,dimensions=[23,20],dry=[173,168],steps=[15,15,11,17],peer=5008,
           extra_entrances=0,events_changed=0,native=False)))
