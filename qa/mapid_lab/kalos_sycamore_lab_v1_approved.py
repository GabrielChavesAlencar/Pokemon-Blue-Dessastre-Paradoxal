"""Pure QA for approved Sycamore laboratory; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "7dec38072e3280587c0b9e76f6885c4cb027df909d408c12240bec4652edd081"
FIX = "4d886787a7ef18a5ab10561a2ad86ecb45e8a5a13f1791de40ce55734f7a0f00"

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
    raw=Path(__file__).with_name("sycamore-lab-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved lab geometry")
    g=json.loads(raw)
    need(g["map"]==5071 and g["sha"]==SHOW and g["dims"]==[21,17],"Wrong preview")
    floor={tuple(q) for q in g["walk"]}
    tr,st=(10,16),(10,15)
    need(len(floor)==246 and {q for q in floor if q[0] in (0,20) or q[1] in (0,16)}=={tr}
         and {k for k in floor if k[1]==9 and 7<=k[0]<=13}=={(9,9),(10,9),(11,9)},
         "Changed lab edge or hall")
    dry=floor-{tr}-{tuple(v["at"]) for v in g["actors"].values()}
    d=dist(dry,st)
    need(len(d)==243,"Changed reachability")
    for name,length in (("KALOS_LAB_RECEPTION",3),("KALOS_PROF_SYCAMORE",11)):
        a=g["actors"][name];x,y=a["at"];q=tuple(a["nearest"])
        near={(x-1,y),(x+1,y),(x,y-1),(x,y+1)}&dry
        need(q in near and d[q]==min(d[p] for p in near)==dist(dry,q)[st]==length,"Changed walkway")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_terrain as t
    import kalos_post_viola as p
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (p,t)),"Wrong source module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [owners[k] for k in (5071,5099)]==["LAB_SYCAMORE","LUMIOSE_SUL"],"Wrong owner")
    z=p.layouts(t.opening_extension());lab=z["LAB_SYCAMORE"];city=z["LUMIOSE_SUL"]
    floor={(x,y) for y,row in enumerate(lab["local_tile_slots"]) for x,v in enumerate(row) if v==t.INDOOR["floor"]}
    need(len(lab["local_tile_slots"])==17 and all(len(r)==21 for r in lab["local_tile_slots"]) and
         floor=={tuple(q) for q in g["walk"]},"Changed original walkability")
    need(lab["links"]=={"LUMIOSE_SUL":{"trigger":[10,16],"standing":[10,15]}} and
         city["links"]["LAB_SYCAMORE"]=={"trigger":[28,16],"standing":[28,17]},"Changed door")
    actual={key:(i,tuple(pos),"BlueKalosPostViola."+cb) for i,pos,key,cb in p.NPCS["LAB_SYCAMORE"]}
    need(actual=={key:(a["event"],tuple(a["at"]),a["callback"]) for key,a in g["actors"].items()},"Changed NPCs")
    code=(root/"scripts/regions"/p.RUNTIME).read_text()
    need(all(k in code for k in g["gate"]),"Changed partner conditions")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_SYCAMORE_LAB_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5071,sha256=SHOW,dimensions=[21,17],dry=[246,243],steps=[3,11],peer=5099,
           npc_ids=[301,302],new_floors=0,events_changed=0,native=False)))
