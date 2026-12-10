"""Detached checks for the exact approved Hall of Fame V1 design."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="d0d37f408e204e893db2601f1eb202947c66c9a4f1bb758f5ac524ef3058f875"
SHOW="52df967688bf22b7b665da4aa2248dfacee75805b784338643e224f19569863a"
KEY="LIGA_KALOS_HALL"
ARENA="LIGA_KALOS_DIANTHA"
COURT="LIGA_KALOS_AZ"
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


raw=Path(__file__).with_name("liga-hall-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW
assert g["identity"]["id"]==5082 and g["native_size"]==[23,18] and g["proposed_size"]==[46,36]
assert g["new_warps"]==g["new_events"]==0 and g["art"]["source_xy_pixels_in_map"] is False
p,q=g["ports"]
assert (p["e"],p["peer"],p["peer_e"],p["gate_to_here"],p["gate_from_here"])==(1,5080,2,"BlueKalosLeagueHall.hall_open?",None)
assert (q["e"],q["peer"],q["peer_e"],q["gate_from_here"],q["gate_to_here"])==(2,5079,1,"BlueKalosLeagueHall.az_open?",None)
assert p["peer_approved_visual"]==[[21,6],[21,7]] and q["peer_approved_visual"] is None
for mode,field,(w,h),count,steps,contacts in (
    ("native","native_walkable",(23,18),100,13,(6,7)),
    ("draft","proposed_walkable",(46,36),436,27,(14,16))):
    f=set(map(tuple,g[field]))
    t,s=map(tuple,p[mode])
    t2,s2=map(tuple,q[mode])
    actors=[tuple(a[mode]) for a in g["actors"]]
    occupied={t,t2,*actors}
    assert len(f)==len(g[field])==count+4 and len(occupied)==4 and occupied<=f
    assert all(0<=x<w and 0<=y<h for x,y in f) and s in adj(t) and s2 in adj(t2)
    dry=f-occupied
    d=walk(dry,s)
    st=g["stats"][mode]
    assert len(d)==count==st["connected"]
    assert d[s2]==walk(dry,s2)[s]==st["south_to_court_gate_each"]==steps
    for a,k,n in zip(actors,("register","recovery"),contacts):
        record=st["interactions"][k]
        pos=tuple(record["standing"])
        assert pos in adj(a) and min(d[t] for t in adj(a)&dry)==d[pos]==walk(dry,pos)[s]==record["roundtrip_each"]==n

src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_league_hall as hall
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5082]==g["identity"] and rows[5080]["symbol"]==ARENA and rows[5079]["symbol"]==COURT
closed=bundle.opening_layouts(league_diantha_mode=True)
assert KEY not in closed and COURT not in closed and KEY not in closed[ARENA]["links"]
v=bundle.opening_layouts(league_hall_mode=True)
assert set(v[KEY]["links"])=={ARENA,COURT}
for peer,port in ((ARENA,p),(COURT,q)):
    for here,there,key,number in ((KEY,peer,"native",port["e"]),(peer,KEY,"peer_native",port["peer_e"])):
        links=v[here]["links"]
        nums={k:b.get("event",i) for i,(k,b) in enumerate(sorted(links.items()),1)}
        assert nums[there]==number and [links[there]["trigger"],links[there]["standing"]]==port[key]
z=v[KEY]["local_tile_slots"]
assert len(z)==18 and all(len(row)==23 for row in z)
floor={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
assert floor|{tuple(p["native"][0]),tuple(q["native"][0])}==set(map(tuple,g["native_walkable"]))
assert hall.ACTIONS[KEY]==tuple((a["e"],tuple(a["native"]),a["name"],a["callback"].split(".")[-1]) for a in g["actors"])
assert hall.GATES[(ARENA,KEY)][0]=="hall" and hall.GATES[(KEY,COURT)][0]=="az"
assert (KEY,ARENA) not in hall.GATES and (COURT,KEY) not in hall.GATES
rb=(Path(hall.__file__).parent/hall.RUNTIME).read_text(encoding="utf-8")
assert all(t in rb for t in ("BlueKalosLeagueDiantha.diantha_won?","team_valid?(attempt[BlueKalosLeagueDiantha::PARTY_PROOF])","proof[ATTACHMENT] == true && archive(local)","pbConfirmMessage(prompt)","proven_run(local).equal?(attempt)","attempt[ATTACHMENT] = true","$player.heal_party"))
assert rb.count("local[ARCHIVE] =")==1
print("KALOS_LIGA_HALL_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5082,geometry_sha256=FIX,preview_sha256=SHOW,dry=[100,436],steps=[13,27],
    registration_and_recovery_unchanged=True,return_free=True,new_warps=0,native=False,integrated=False)))
