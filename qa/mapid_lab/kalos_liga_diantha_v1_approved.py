"""Validate the exact approved Diantha design against pinned MapID source."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="b2cf9f5282328ed9a91dd1d9bcb7684be97de17422600a0461d3a85ff9635bee"
SHOW="d706eac10ca2a0bb557d2bd66618c22a6b1872df7977182b748e89a15be5f6f3"
KEY="LIGA_KALOS_DIANTHA"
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


HALL="LIGA_KALOS_HALL"
raw=Path(__file__).with_name("liga-diantha-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW
assert g["identity"]["id"]==5080 and g["native_size"]==[23,19] and g["proposed_size"]==[42,58]
assert g["new_warps"]==g["new_events"]==0 and not g["new_field_hazards"] and not g["original_k_elevator_added"]
p,q=g["ports"]
assert (p["e"],p["peer"],p["peer_e"],p["gate_to_here"],p["gate_from_here"])==(1,5086,6,"BlueKalosLeagueDiantha.arena_open?",None)
assert (q["e"],q["peer"],q["peer_e"],q["gate_from_here"],q["gate_to_here"],q["only_profile"])==(2,5082,1,"BlueKalosLeagueHall.hall_open?",None,"league_hall_mode")
assert p["peer_approved_visual"]==[[21,10],[21,11]]
for mode,field,dims,count,hcount,steps,center in (
    ("native","native_walkable",(23,19),144,144,(10,7),15),
    ("draft","proposed_walkable",(42,58),891,908,(35,19),50)):
    f=set(map(tuple,g[field]))
    trigger,stand=map(tuple,p[mode])
    end,near=map(tuple,q[mode])
    actors=[tuple(a[mode]) for a in g["actors"]]
    assert len(f)==len(g[field])==count+3
    extra=set(map(tuple,g["hall_profile_extra_"+mode+"_walkable"]))
    assert extra.isdisjoint(f) and end in extra and end not in f
    assert all(0<=x<dims[0] and 0<=y<dims[1] for x,y in f|extra)
    assert {trigger,*actors}<=f and stand in adj(trigger) and near in adj(end)
    dry=f-{trigger,*actors}
    d=walk(dry,stand)
    hall=(dry|extra)-{end}
    s=g["stats"][mode]
    assert len(d)==count==s["connected"] and len(walk(hall,stand))==hcount==s["hall_profile_connected"]
    assert walk(hall,stand)[near]==walk(hall,near)[stand]==center
    assert s["center_threshold_steps"]==[center,center]
    for a,k,n in zip(actors,("diantha","return_post"),steps):
        forward,back,pos=s["actions"][k]
        pos=tuple(pos)
        assert pos in adj(a) and min(d[t] for t in adj(a)&dry)==d[pos]==walk(dry,pos)[stand]==forward==back==n

src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_league_diantha as champion
import kalos_league_hall as hallmod
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5080]==g["identity"] and rows[5086]["symbol"]==HUB and rows[5082]["symbol"]==HALL
assert KEY not in bundle.opening_layouts(league_wings_mode=True)
for ready in (False,True):
    v=bundle.opening_layouts(league_diantha_mode=True,league_hall_mode=ready)
    assert set(v[KEY]["links"])==({HUB,HALL} if ready else {HUB})
    if not ready:
        assert HALL not in v
    for peer,port in ((HUB,p),(HALL,q)) if ready else ((HUB,p),):
        for here,there,key,number in ((KEY,peer,"native",port["e"]),(peer,KEY,"peer_native",port["peer_e"])):
            links=v[here]["links"]
            nums={k:b.get("event",i) for i,(k,b) in enumerate(sorted(links.items()),1)}
            assert nums[there]==number and [links[there]["trigger"],links[there]["standing"]]==port[key]
    z=v[KEY]["local_tile_slots"]
    assert len(z)==19 and all(len(row)==23 for row in z)
    floor={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
    expected=set(map(tuple,g["native_walkable"]))
    if ready:
        expected|=set(map(tuple,g["hall_profile_extra_native_walkable"]))
    assert floor|{tuple(p["native"][0])}==expected
assert champion.ACTIONS[KEY]==tuple((a["e"],tuple(a["native"]),a["name"],a["callback"].split(".")[-1]) for a in g["actors"])
assert champion.GATE==(HUB,KEY) and (HALL,KEY) not in hallmod.GATES and hallmod.GATES[(KEY,HALL)][0]=="hall"
rb=(Path(champion.__file__).parent/champion.RUNTIME).read_text(encoding="utf-8")
hb=(Path(hallmod.__file__).parent/hallmod.RUNTIME).read_text(encoding="utf-8")
assert all(t in rb for t in ("BlueKalosLeagueEntry.attempt(local).equal?(record)","record[RECEIPT] = true","record[PARTY_PROOF] = team"))
assert all(t in hb for t in ("BlueKalosLeagueDiantha.diantha_won?","team_valid?(attempt[BlueKalosLeagueDiantha::PARTY_PROOF])","!!proven_run"))
print("KALOS_LIGA_DIANTHA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5080,geometry_sha256=FIX,preview_sha256=SHOW,dry=[144,891],hall_dry=[144,908],
    hall_steps=[15,50],guards_unchanged=True,return_free=True,new_warps=0,native=False,integrated=False)))
