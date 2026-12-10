"""Check a tile transcription of the exact approved comparison, not the original geometry file."""
from collections import deque
import json
from pathlib import Path
import subprocess
import sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "51c9f41390a12ff5f0d79e1e9084e7bf43f83785e8e1ee74147123851a7c09f9"
KEY = "SNOWBELLE_ALA_OESTE"
HUB = "SNOWBELLE_GINASIO"
# Inclusive y and x ranges, transcribed from the 16 x 34 native tile panel.
BANDS = ((6,6,4,8),(7,12,3,9),(13,18,3,12),(19,20,8,12),
         (21,21,3,12),(22,27,3,13),(28,32,8,12),(33,33,10,10))
PROPOSED = ((5,23),(10,17),(5,8))
EVENTS = ((4801,(7,10),"ICEBERG_IMELDA","battle(:imelda)"),
          (4802,(12,8),"ICEBERG_VIKTOR","battle(:viktor)"),
          (4803,(7,4),"ICEBERG_CONSOLE_W","rotate(:west)"))

def adj(p):
    x,y=p
    return {(x-1,y),(x+1,y),(x,y-1),(x,y+1)}

def walk(f,start):
    assert start in f
    d,q={start:0},deque([start])
    while q:
        p=q.popleft()
        for n in (adj(p)&f)-d.keys():
            d[n]=d[p]+1
            q.append(n)
    return d

def check(floor, trigger, stand, actors, size, count, steps):
    assert stand in adj(trigger)
    assert all(0<=x<size[0] and 0<=y<size[1] for x,y in floor)
    assert set(actors)<=floor and len({trigger,stand,*actors})==5
    f=floor-{trigger,*actors}
    assert len(f)==count
    out=walk(f,stand)
    assert len(out)==count
    for a,n in zip(actors,steps):
        access=adj(a)&out.keys()
        assert min(out[t] for t in access)==min(walk(f,t)[stand] for t in access)==n

floor={(x,y) for y0,y1,x0,x1 in BANDS for x in range(x0,x1+1) for y in range(y0,y1+1)}
check(floor,(10,33),(10,32),PROPOSED,(16,34),215,(13,14,28))
src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_snowbelle_gym as gym
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5144]["symbol"]==KEY and rows[5145]["symbol"]==HUB
v=bundle.opening_layouts(snowbelle_gym_mode=True)
def pair(m,peer):
    links=v[m]["links"]
    numbers={p:entry.get("event",i) for i,(p,entry) in enumerate(sorted(links.items()),1)}
    return (numbers[peer],links[peer]["trigger"],links[peer]["standing"])
assert set(v[KEY]["links"])=={HUB}
assert pair(KEY,HUB)==(1,[10,16],[10,15]) and pair(HUB,KEY)==(2,[3,9],[4,9])
z=v[KEY]["local_tile_slots"]
assert len(z)==17 and all(len(r)==21 for r in z) and gym.ACTIONS[KEY]==EVENTS
native={(x,y) for y,r in enumerate(z) for x,s in enumerate(r) if s==terrain.INDOOR["floor"]}
check(native|{(10,16)},(10,16),(10,15),tuple(e[1] for e in EVENTS),(21,17),97,(7,8,13))
assert gym.GATES[(HUB,"SNOWBELLE_WULFRIC")][0]=="arena" and (KEY,HUB) not in gym.GATES
rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
assert "west: [1, [:imelda, :viktor]]" in rb and "orientation(local, side) == target && guards.all?" in rb
print("KALOS_SNOWBELLE_ALA_OESTE_V1_TRANSCRIPTION_QA_OK "+json.dumps(dict(
    map=5144,preview_sha256=SHOW,reconstruction=True,exact_geometry_file=False,
    dry=[97,215],steps=[[7,8,13],[13,14,28]],sole_peer=5145,
    arena_guard_unchanged=True,new_warps=0,native=False,integrated=False)))
