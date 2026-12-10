"""Check approved Wikstrom chamber V1 geometry against the pinned source, without mounting."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="d84653c78dd94de88abfb5444da54da1521920274019c3600e34d00951cb0764"
SHOW="90d4a1c7bc4451722556a65255462a3800e5a84e0b5aa3634bbfaeccac8aa813"
KEY="LIGA_KALOS_WIKSTROM"
HUB="LIGA_KALOS_VESTIBULO"
def adj(pair):
    x,y=pair
    return {(x-1,y),(x+1,y),(x,y-1),(x,y+1)}
def walk(f,p):
    assert p in f
    d,q={p:0},deque([p])
    while q:
        a=q.popleft()
        for b in (adj(a)&f)-d.keys():
            d[b]=d[a]+1
            q.append(b)
    return d

raw=Path(__file__).with_name("liga-wikstrom-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW
assert g["identity"]["id"]==5087 and g["native_size"]==[21,17] and g["proposed_size"]==[52,51]
assert g["new_warps"]==0 and g["original_anteroom_reference_only"]
p,a=g["port"],g["actor"]
assert (p["e"],p["peer"],p["peer_e"],p["in_gate"],p["out_gate"])==(1,5086,4,"BlueKalosLeagueWings.room_open?",None)
assert p["native"]==[[10,16],[10,15]] and p["draft"]==[[26,48],[26,47]]
assert p["peer_native"]==[[9,5],[9,6]] and p["peer_approved_visual"]==[[11,14],[11,15]]
for mode,field,(w,h),count,steps in (("native","native_walkable",(21,17),96,13),
                                    ("draft","proposed_walkable",(52,51),605,33)):
    trigger,stand=map(tuple,p[mode])
    actor=tuple(a[mode])
    f=set(map(tuple,g[field]))
    assert len(f)==len(g[field])==count+2 and all(0<=x<w and 0<=y<h for x,y in f)
    occupied={trigger,actor}
    assert len(occupied)==2 and occupied<=f and stand in adj(trigger)
    dry=f-occupied
    d=walk(dry,stand)
    st=g["stats"][mode]; contact=tuple(st["standing"])
    assert len(d)==count==st["connected"]
    assert contact in adj(actor) and d[contact]==st["steps_to_wikstrom"]==steps
    assert min(d[t] for t in adj(actor)&dry)==walk(dry,contact)[stand]==st["steps_back"]==steps

src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_league_entry as entry
import kalos_league_wings as wings
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5087]==g["identity"] and rows[5086]["symbol"]==HUB
assert KEY not in bundle.opening_layouts(league_entry_mode=True)
v=bundle.opening_layouts(league_wings_mode=True)
assert set(v[KEY]["links"])=={HUB}
for here,there,key,number in ((KEY,HUB,"native",1),(HUB,KEY,"peer_native",4)):
    links=v[here]["links"]
    nums={k:b.get("event",i) for i,(k,b) in enumerate(sorted(links.items()),1)}
    assert nums[there]==number and [links[there]["trigger"],links[there]["standing"]]==p[key]
z=v[KEY]["local_tile_slots"]
assert len(z)==17 and all(len(row)==21 for row in z)
tiles={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
assert tiles|{tuple(p["native"][0])}==set(map(tuple,g["native_walkable"]))
assert wings.ACTIONS[KEY]==((a["e"],tuple(a["native"]),a["name"],a["callback"]),)==((5201,(10,5),"LEAGUE_WIKSTROM","battle(:wikstrom)"),)
assert (KEY,HUB) not in wings.GATES and (HUB,KEY) in wings.GATES
wr=(Path(wings.__file__).parent/wings.RUNTIME).read_text(encoding="utf-8")
assert "ready? && defined?(BlueKalosLeagueEntry) && BlueKalosLeagueEntry.room_open?" in wr
assert "BlueKalosLeagueEntry." in Path(wings.__file__).read_text(encoding="utf-8")
rb=(Path(entry.__file__).parent/entry.RUNTIME).read_text(encoding="utf-8")
assert all(k in rb for k in ('record["status"] == "active"','attempt(local).equal?(record) && room_open?','record["wins"][receipt] = true','replace_attempt(local, "failed")'))
print("KALOS_LIGA_WIKSTROM_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5087,geometry_sha256=FIX,preview_sha256=SHOW,dry=[96,605],steps=[13,33],
    sole_peer=5086,attempt_guard_unchanged=True,outgoing_free=True,new_warps=0,native=False,integrated=False)))
