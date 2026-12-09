"""Pure QA for approved Ambrette fossil laboratory; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "6b0e1f97dd4dc153decb080e100ecbee1d45fb3f8a4cba9645c1b788bb1909ae"
FIX = "26af995a23f544769e0276452912656396c88e26007433c34cfc185cd766c8f2"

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
    raw=Path(__file__).with_name("ambrette-fossil-lab-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved geometry")
    g=json.loads(raw)
    need(g["map"]==5070 and g["sha"]==SHOW and g["dims"]==[17,13],"Wrong preview")
    floor={tuple(q) for q in g["walk"]};tr,st,npc=(8,12),(8,11),(8,4)
    need(len(floor)==143 and {q for q in floor if q[0] in (0,16) or q[1] in (0,12)}=={tr},"Extra threshold")
    dry=floor-{tr,npc};d=dist(dry,st)
    need(len(d)==141,"Failed floor reachability")
    for p,n in (((8,5),6),((7,4),8),((9,4),8)):
        need(d[p]==dist(dry,p)[st]==n,"Changed assistant approach")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_opening_terrain as t
    import kalos_ambrette as a
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,t,a)),"Wrong source module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [owners[k] for k in (5070,5011)]==["LAB_FOSSEIS","AMBRETTE"],"Wrong owner")
    z=b.opening_layouts(ambrette=True);lab=z["LAB_FOSSEIS"];town=z["AMBRETTE"]
    tab=lab["local_tile_slots"]
    floor={(x,y) for y,row in enumerate(tab) for x,v in enumerate(row) if v==t.INDOOR["floor"]}
    need(len(tab)==13 and all(len(r)==17 for r in tab) and floor=={tuple(p) for p in g["walk"]},"Changed source floor")
    need(lab["links"]=={"AMBRETTE":{"trigger":[8,12],"standing":[8,11]}} and
         town["links"]["LAB_FOSSEIS"]==g["port"]["peer_source"],"Changed door")
    need(a.NPCS["LAB_FOSSEIS"]==((701,(8,4),"KALOS_FOSSIL_ASSISTANT","lab_restore"),),"Changed assistant")
    code=(root/"scripts/regions"/a.RUNTIME).read_text()
    need(g["fossil"] in code and g["stone"] in code and
         "FOSSILS = { :JAWFOSSIL => :TYRUNT, :SAILFOSSIL => :AMAURA }" in code,"Changed fossil or Aerodactylite conditions")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_AMBRETTE_FOSSIL_LAB_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5070,sha256=SHOW,dimensions=[17,13],dry=[143,141],assistant=701,steps=6,peer=5011,
           rules_unchanged=True,events_changed=0,native=False)))
