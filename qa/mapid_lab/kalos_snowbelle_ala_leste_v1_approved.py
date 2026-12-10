"""Check approved East Wing V1 geometry against the pinned source, without mounting."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="e77050a199fffbbd4514cbe0cc2837f4e5a4c8d89876e98bd8e2da64e48002be"
SHOW="edf2de5f1efdc8c6c194483817fc1cc48981f6ea8837c8a300a9b081d6cd8552"
KEY="SNOWBELLE_ALA_LESTE"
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

raw=Path(__file__).with_name("snowbelle-ala-leste-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW and not g["new_puzzle_or_gameplay"]
assert g["identity"]["id"]==5143 and g["native_size"]==[21,17] and g["proposed_size"]==[16,34]
p=g["port"]
assert (p["e"],p["peer"],p["peer_e"],p["gate"])==(1,5145,3,None)
assert p["native"]==[[10,16],[10,15]] and p["draft"]==[[7,33],[7,32]]
assert p["peer_native"]==[[23,9],[22,9]] and p["peer_approved"]==[[27,51],[26,51]]
for mode,field,(w,h),count,steps in (("native","native_walkable",(21,17),91,[4,9,13]),
                                    ("draft","proposed_walkable",(16,34),182,[7,21,28])):
    trigger,stand=map(tuple,p[mode])
    actors=[tuple(a[mode]) for a in g["actors"]]
    f=set(map(tuple,g[field]))
    occupied={trigger,*actors}
    assert len(f)==len(g[field])==count+4 and all(0<=x<w and 0<=y<h for x,y in f)
    assert len(occupied)==4 and occupied<=f and stand in adj(trigger)
    dry=f-occupied
    d=walk(dry,stand)
    assert len(d)==count==g["stats"][mode]["dry"]
    for a,n,rec in zip(actors,steps,g["stats"][mode]["paths"],strict=True):
        contact=tuple(rec["standing"])
        assert contact in adj(a) and d[contact]==rec["steps"]==n
        assert min(d[t] for t in adj(a)&dry)==walk(dry,contact)[stand]==n

src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_snowbelle_gym as gym
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5143]==g["identity"] and rows[5145]["symbol"]==HUB
v=bundle.opening_layouts(snowbelle_gym_mode=True)
assert set(v[KEY]["links"])=={HUB}
for here,there,key,number in ((KEY,HUB,"native",1),(HUB,KEY,"peer_native",3)):
    links=v[here]["links"]
    nums={k:a.get("event",i) for i,(k,a) in enumerate(sorted(links.items()),1)}
    assert nums[there]==number and [links[there]["trigger"],links[there]["standing"]]==p[key]
z=v[KEY]["local_tile_slots"]
assert len(z)==17 and all(len(row)==21 for row in z)
tiles={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
assert tiles|{tuple(p["native"][0])}==set(map(tuple,g["native_walkable"]))
assert gym.ACTIONS[KEY]==tuple((a["e"],tuple(a["native"]),a["name"],a["callback"]) for a in g["actors"])
assert (KEY,HUB) not in gym.GATES and gym.GATES[(HUB,"SNOWBELLE_WULFRIC")][0]=="arena"
rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
assert "east: [3, [:shannon, :theo]]" in rb and "orientation(local, side) == target && guards.all?" in rb
print("KALOS_SNOWBELLE_ALA_LESTE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5143,geometry_sha256=FIX,preview_sha256=SHOW,dry=[91,182],steps=[[4,9,13],[7,21,28]],
    sole_peer=5145,arena_guard_unchanged=True,new_warps=0,native=False,integrated=False)))
