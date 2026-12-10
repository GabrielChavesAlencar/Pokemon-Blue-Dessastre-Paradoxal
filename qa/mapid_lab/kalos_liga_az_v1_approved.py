"""Detached checks for the exact approved AZ ceremonial court V1 design."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="77670edea2cbc7658d287d72aa4463ea116d1cf8d95d4ccc178c33f6d0bd8e67"
SHOW="26748b7c19079e576cc4aef85f9085b9ca3eedd975cdbdd07aee173d0d5e3208"
KEY="LIGA_KALOS_AZ"
HALL="LIGA_KALOS_HALL"
MEMORIAL="LIGA_KALOS_MEMORIAL"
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


raw=Path(__file__).with_name("liga-az-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW
assert g["identity"]["id"]==5079 and g["native_size"]==[27,18] and g["proposed_size"]==[54,36]
assert g["no_global_credits"] and g["no_parade"] and g["no_automatic_transport"]
assert g["new_warps"]==g["new_events"]==0 and g["art"]["source_xy_pixels_in_map"] is False
p,q=g["ports"]
assert (p["e"],p["peer"],p["peer_e"],p["gate_to_here"],p["gate_from_here"])==(1,5082,2,"BlueKalosLeagueHall.az_open?",None)
assert (q["e"],q["peer"],q["peer_e"],q["gate_from_here"],q["gate_to_here"])==(2,5084,1,"BlueKalosLeagueHall.memorial_open?",None)
assert p["peer_approved_visual"]==[[23,7],[23,8]] and q["peer_approved_visual"] is None
for mode,field,(w,h),count,steps,contacts in (
    ("native","native_walkable",(27,18),158,14,(8,8)),
    ("draft","proposed_walkable",(54,36),516,29,(17,19))):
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
    assert d[s2]==walk(dry,s2)[s]==st["hall_to_memorial_threshold_each"]==steps
    for a,k,n in zip(actors,("az","return_post"),contacts):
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
assert reg["source"]==PIN and rows[5079]==g["identity"] and rows[5082]["symbol"]==HALL and rows[5084]["symbol"]==MEMORIAL
closed=bundle.opening_layouts(league_diantha_mode=True)
assert all(k not in closed for k in (KEY,HALL,MEMORIAL))
v=bundle.opening_layouts(league_hall_mode=True)
assert set(v[KEY]["links"])=={HALL,MEMORIAL}
for peer,port in ((HALL,p),(MEMORIAL,q)):
    for here,there,key,number in ((KEY,peer,"native",port["e"]),(peer,KEY,"peer_native",port["peer_e"])):
        links=v[here]["links"]
        nums={k:b.get("event",i) for i,(k,b) in enumerate(sorted(links.items()),1)}
        assert nums[there]==number and [links[there]["trigger"],links[there]["standing"]]==port[key]
z=v[KEY]["local_tile_slots"]
assert len(z)==18 and all(len(row)==27 for row in z)
floor={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
assert floor|{tuple(p["native"][0]),tuple(q["native"][0])}==set(map(tuple,g["native_walkable"]))
assert hall.ACTIONS[KEY]==tuple((a["e"],tuple(a["native"]),a["name"],a["callback"].split(".")[-1]) for a in g["actors"])
assert hall.GATES[(HALL,KEY)][0]=="az" and hall.GATES[(KEY,MEMORIAL)][0]=="memorial"
assert (KEY,HALL) not in hall.GATES and (MEMORIAL,KEY) not in hall.GATES
rb=(Path(hall.__file__).parent/hall.RUNTIME).read_text(encoding="utf-8")

assert all(t in rb for t in ("proof[ATTACHMENT] == true && archive(local)",
    "!!(az_open? && postgame_local?)", "pbConfirmMessage", 
    "proven_run(local).equal?(source) &&", "archive(local).equal?(record) && az_open?",
    'native_result(:BLUE_KALOS_EPILOGUE_AZ, "AZ")'))
az=rb.split("  def self.az\n",1)[1].split("  def self.show_party",1)[0]
assert az.count('record["az_native_win"] = true')==1 and "if decision == 1" in az and "if [2, 3, 5].include?(decision)" in az
assert az.index('if record["az_native_win"] == true')<az.index("native_result")
assert "local[ARCHIVE] =" not in az and "replace_attempt" not in az
print("KALOS_LIGA_AZ_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5079,geometry_sha256=FIX,preview_sha256=SHOW,dry=[158,516],steps=[14,29],
    local_archive_rule_unchanged=True,memorial_only=True,return_free=True,new_warps=0,native=False,integrated=False)))
