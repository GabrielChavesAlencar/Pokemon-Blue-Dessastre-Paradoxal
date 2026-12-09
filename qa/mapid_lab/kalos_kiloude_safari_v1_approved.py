"""Pure QA for approved Kiloude Safari observation area; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "6b17b51d6be2fb1b57cbd2c14c7b52bd3c5928d70268d33aabcfdbe87ef1281a"
FIX = "253702506e0eb70e04016c20f11d8a8d7e0a1ede1f245a6ee233002395a167d6"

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
    raw=Path(__file__).with_name("kiloude-safari-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved geometry")
    g=json.loads(raw)
    need(g["map"]==5068 and g["sha"]==SHOW and g["dims"]==[[25,17],[50,34]] and g["trees"]==31,"Wrong approved preview")
    native,draft=({tuple(t) for t in r} for r in g["walk"])
    need(draft=={(x*2+i,y*2+j) for x,y in native for i in (0,1) for j in (0,1)},"Not an exact 2x scale")
    grass={tuple(t) for t in g["grass"]}
    need(len(grass)==263 and not grass&draft,"Decorative grass overlaps paths")
    for i,(w,h) in enumerate(g["dims"]):
        walk=(native,draft)[i]
        start,sign=(((12,15),(12,9)),((24,31),(24,18)))[i]
        need(len(walk)==[138,552][i] and all(0<x<w-1 and 0<y<h-1 for x,y in walk),"New threshold/edge contact")
        floor=walk-{sign}
        reached=dist(floor,start)
        need(len(reached)==len(walk)-1,"Unreachable dry cells")
        x,y=sign
        d,q=min((reached[q],q) for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if q in reached)
        need(d==[5,12][i] and dist(floor,q)[start]==d,"Changed sign approach")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_friend_safari as f
    import kalos_kiloude_train as t
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,f,t)),"Wrong source module")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    m={x["id"]:x["symbol"] for x in c["maps"]}
    need(c["source"]==PIN and [m[i] for i in (5067,5068,5069)]==[t.CITY,f.YARD,f.FRONT],"Changed map owners")
    blocked=b.opening_layouts(maison_mode=True)
    need(f.YARD not in blocked and f.FRONT not in blocked,"Ungated Safari profile")
    active=b.opening_layouts(friend_safari_mode=True)
    yard=active[f.YARD]
    front=active[f.FRONT]
    need(len(yard["local_tile_slots"])==17 and all(len(row)==25 for row in yard["local_tile_slots"]),"Changed yard extent")
    need(set(yard["links"])=={f.FRONT} and yard["links"][f.FRONT]["trigger"]==[12,16] and
         yard["links"][f.FRONT]["standing"]==[12,15],"Wrong yard return")
    need(front["links"][f.YARD]=={"trigger":[9,0],"standing":[9,1],"event":2}
         and f.YARD not in active[t.CITY]["links"] and f.GATE==(f.FRONT,f.YARD),"Changed reception approach")
    need(f.STOPS[f.YARD]==((6901,(12,9),"KALOS_SAFARI_RULES","site_notice"),),"Changed notice")
    runtime=(root/"scripts/regions/KalosFriendSafari.rb").read_text()
    need("BlueKalosFriendSafari.visit_allowed?" in Path(f.__file__).read_text() and
         "BlueKalosMaisonSingles.admitted?" in runtime and "File.read(READY).strip == READY_VALUE" in runtime,
         "Missing Safari access guard")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_KILOUDE_SAFARI_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
          map=5068,sha256=SHOW,dry=[138,552],notice_each_way=[5,12],trees=31,only_peer=5069,
          direct_city_exit=False,new_encounters=False,events_changed=0,native=False)))
