"""Check approved Wulfric arena V1 geometry against the pinned source, without mounting."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="94eafbd7899fbefec18bcd3f47fbe9f87b3cd59ae09dfc9ce6b06df4eb93ca63"
SHOW="ccc9bd03f2e15f690ed0d82a1d29a3b099b362e512572e6f87a89e84a903702b"
KEY="SNOWBELLE_WULFRIC"
HUB="SNOWBELLE_GINASIO"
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

raw=Path(__file__).with_name("snowbelle-wulfric-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW and not g["new_puzzle_or_gameplay"]
assert g["identity"]["id"]==5146 and g["native_size"]==[21,16] and g["proposed_size"]==[24,28]
p,a=g["port"],g["actor"]
assert (p["e"],p["peer"],p["peer_e"],p["in_gate"],p["out_gate"])==(1,5145,4,"arena_open?",None)
assert p["native"]==[[10,15],[10,14]] and p["draft"]==[[11,27],[11,26]]
assert p["peer_native"]==[[13,2],[13,3]] and p["peer_approved"]==[[15,6],[15,7]]
for mode,field,(w,h),count,steps in (("native","native_walkable",(21,16),125,9),
                                    ("draft","proposed_walkable",(24,28),303,22)):
    trigger,stand=map(tuple,p[mode])
    actor=tuple(a[mode])
    f=set(map(tuple,g[field]))
    assert len(f)==len(g[field])==count+2 and all(0<=x<w and 0<=y<h for x,y in f)
    occupied={trigger,actor}
    assert len(occupied)==2 and occupied<=f and stand in adj(trigger)
    dry=f-occupied
    d=walk(dry,stand)
    st=g["stats"][mode]; contact=tuple(st["approach"])
    assert len(d)==count==st["connected"]
    assert contact in adj(actor) and d[contact]==st["forward"]==steps
    assert min(d[t] for t in adj(actor)&dry)==walk(dry,contact)[stand]==st["return_steps"]==steps

src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_snowbelle_gym as gym
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5146]==g["identity"] and rows[5145]["symbol"]==HUB
v=bundle.opening_layouts(snowbelle_gym_mode=True)
assert set(v[KEY]["links"])=={HUB}
for here,there,key,number in ((KEY,HUB,"native",1),(HUB,KEY,"peer_native",4)):
    links=v[here]["links"]
    nums={k:b.get("event",i) for i,(k,b) in enumerate(sorted(links.items()),1)}
    assert nums[there]==number and [links[there]["trigger"],links[there]["standing"]]==p[key]
z=v[KEY]["local_tile_slots"]
assert len(z)==16 and all(len(row)==21 for row in z)
tiles={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
assert tiles|{tuple(p["native"][0])}==set(map(tuple,g["native_walkable"]))
assert gym.ACTIONS[KEY]==((a["e"],tuple(a["native"]),a["name"],a["callback"]),)==((4801,(10,4),"ICEBERG_WULFRIC","wulfric"),)
assert (KEY,HUB) not in gym.GATES and gym.GATES[(HUB,KEY)][0]=="arena"
rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
assert all(k in rb for k in ("west: [1, [:imelda, :viktor]]","east: [3, [:shannon, :theo]]","local && gym_open? && WINGS.all?","orientation(local, side) == target && guards.all?"))
print("KALOS_SNOWBELLE_WULFRIC_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5146,geometry_sha256=FIX,preview_sha256=SHOW,dry=[125,303],steps=[9,22],
    sole_peer=5145,arena_guard_unchanged=True,outgoing_free=True,new_warps=0,native=False,integrated=False)))
