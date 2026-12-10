"""Check approved Victory Road entrance cave V1 geometry against the pinned source, without mounting."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="3679957f5606ad5988762a587828f87980f4c2783cdb5884dc3eb18bcb7db0ec"
SHOW="7fed10322ba54f6ee72e482384d27876f9bf4a815c253ea79859a46d91af0e2a"
KEY="VITORIA_ENTRADA"
PORTICO="PORTICO_R21_R22"
TERRACE="VITORIA_RUINAS"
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

raw=Path(__file__).with_name("vitoria-ecos-v2-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW and not g["new_puzzle_or_gameplay"]
assert g["identity"]["id"]==5161 and g["native_size"]==[29,23] and g["proposed_size"]==[48,70]
assert g["new_warps"]==0 and g["water_visual_only"] and g["encounter_table_remains"]=="Cave,18"
assert g["source_xy_optional_marks_no_new_events"]==["F","J"]
p,u=(g["ports"][label] for label in ("portico","terraco"))
assert (p["e"],p["peer"],p["peer_e"],p["in_gate"],p["out_gate"])==(1,5108,3,"entry_open?",None)
assert (u["e"],u["peer"],u["peer_e"],u["in_gate"],u["out_gate"])==(2,5164,1,None,None)
assert p["draft"]==[[38,63],[38,62]] and u["draft"]==[[4,43],[4,44]]
for mode,field,(w,h),count,steps in (("native","native_walkable",(29,23),236,29),
                                    ("draft","proposed_walkable",(48,70),493,64)):
    pairs=[tuple(map(tuple,port[mode])) for port in (p,u)]
    actors=[tuple(a[mode]) for a in g["actors"]]
    f=set(map(tuple,g[field]))
    occupied={pairs[0][0],pairs[1][0],*actors}
    assert len(f)==len(g[field])==count+4 and all(0<=x<w and 0<=y<h for x,y in f)
    assert len(occupied)==4 and occupied<=f and all(s in adj(t) for t,s in pairs)
    dry=f-occupied
    out,back=[walk(dry,s) for t,s in pairs]
    rec=g["stats"][mode]
    assert len(out)==len(back)==count==rec["connected"]
    assert [out[pairs[1][1]],back[pairs[0][1]]]==rec["roundtrip"]==[steps,steps]
    for a,r in zip(actors,rec["actors"],strict=True):
        contact=tuple(r["standing"])
        assert contact in adj(a) and [out[contact],back[contact]]==r["distance_from_p"]
    if mode=="draft":
        water=set(map(tuple,g["proposed_water_excluded"]))
        assert water and not f&water and all(0<=x<w and 0<=y<h for x,y in water)

src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_victory_road as vr
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5161]==g["identity"] and rows[5108]["symbol"]==PORTICO and rows[5164]["symbol"]==TERRACE
v=bundle.opening_layouts(victory_road_mode=True)
assert set(v[KEY]["links"])=={PORTICO,TERRACE}
for peer,port in ((PORTICO,p),(TERRACE,u)):
    for here,there,k,n in ((KEY,peer,"native","e"),(peer,KEY,"peer_native","peer_e")):
        links=v[here]["links"]
        nums={l:a.get("event",i) for i,(l,a) in enumerate(sorted(links.items()),1)}
        assert nums[there]==port[n] and [links[there]["trigger"],links[there]["standing"]]==port[k]
z=v[KEY]["local_tile_slots"]
assert len(z)==23 and all(len(row)==29 for row in z)
tiles={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
assert tiles|{tuple(p["native"][0]),tuple(u["native"][0])}==set(map(tuple,g["native_walkable"]))
assert vr.ACTIONS[KEY]==tuple((a["e"],tuple(a["native"]),a["name"],a["callback"]) for a in g["actors"])
assert sum(row[0] for row in vr.CAVE[KEY])==100
assert {k:r[0] for k,r in vr.GATES.items()}=={(PORTICO,KEY):"entry",(TERRACE,"VITORIA_GALERIA_ALTA"):"upper"}
rb=(Path(vr.__file__).parent/vr.RUNTIME).read_text(encoding="utf-8")
assert all(k in rb for k in ("BADGES.all?","badges_ready? && local","kalos_victory_robbie_won","kalos_victory_rival_variant","kalos_victory_rival_won"))
print("KALOS_VITORIA_ECOS_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5161,geometry_sha256=FIX,preview_sha256=SHOW,dry=[236,493],steps=[29,64],
    peers=[5108,5164],guards_unchanged=True,water_walkable=False,new_warps=0,native=False,integrated=False)))
