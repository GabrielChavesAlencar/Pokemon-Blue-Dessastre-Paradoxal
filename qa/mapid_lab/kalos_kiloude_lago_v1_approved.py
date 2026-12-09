"""Pure QA for approved Kiloude north pond; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "c4e52618b52b590427f758cb531437eb5e725fe23c079d612379a6a1e25f4f46"
FIX = "147af87fc87b009bf9770118c63cad4add013763e1e05fc54b1ef7ef796eb9a6"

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
    data=Path(__file__).with_name("kiloude-lago-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==FIX,"Unapproved geometry")
    g=json.loads(data)
    need(g["map"]==5064 and g["sha"]==SHOW and g["dims"]==[[23,18],[48,31]] and g["trees"]==37,"Wrong approved preview")
    for i,(w,h) in enumerate(g["dims"]):
        walk={tuple(k) for k in g["foot"][i]}
        water={tuple(k) for k in g["water"][i]}
        start=tuple(g["starts"][i])
        actors={k:tuple(v) for k,v in g["actors"][i].items()}
        need(len(water)==48 and not (walk&water) and all(0<=x<w and 0<=y<h for x,y in walk|water), "Water must remain outside dry path")
        floor=walk-set(actors.values())
        reached=dist(floor,start)
        need(len(reached)==[121,172][i], "Changed reachability")
        for key,(x,y) in actors.items():
            approaches=sorted((reached[q],q) for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if q in reached)
            need(bool(approaches),"Missing dry actor approach")
            d,q=approaches[0]
            need(d==dist(floor,q)[start]=={"6501":[10,16],"6502":[4,2]}[key][i],"Wrong roundtrip")
    return g

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_kiloude_rival as r
    import kalos_kiloude_train as t
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,r,t)),"Wrong source module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    m={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [m[i] for i in (5064,5067)]==[r.POND,t.CITY],"Changed map owners")
    blocked=b.opening_layouts(maison_mode=True)
    need(r.POND not in blocked and r.POND not in blocked[t.CITY]["links"],"Ungated pond")
    active=b.opening_layouts(kiloude_rival_mode=True)
    pond=active[r.POND]
    need(len(pond["local_tile_slots"])==18 and all(len(row)==23 for row in pond["local_tile_slots"]),"Changed pond extent")
    need(set(pond["links"])=={t.CITY} and pond["links"][t.CITY]["trigger"]==[14,17] and
         pond["links"][t.CITY]["standing"]==[14,16],"Wrong pond return")
    need(active[t.CITY]["links"][r.POND]=={"trigger":[27,7],"standing":[27,8],"event":3}
         and r.EDGE==(t.CITY,r.POND),"Changed plaza approach")
    need(len(r.WATER)==48 and [(i,p) for i,p,*_ in r.ACTIONS]==[(6501,(16,7)),(6502,(12,13))],"Changed source field contacts")
    need("BlueKalosKiloudeRival.eligible?" in Path(r.__file__).read_text() and
         "identity(progress) && BlueKalosMaisonSingles.native_participation_proof(progress)" in
         (root/"scripts/regions/KalosKiloudeRival.rb").read_text(),"Missing source gate")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_KILOUDE_LAGO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5064,sha256=SHOW,water=[48,48],dry=[121,172],draft_approaches=[16,2],original_peers=[5067],
            gate="maison_participation",new_surf=False,events_changed=0,native=False)))
