"""Check approved Victory Road upper gallery V1 geometry against the pinned source, without mounting."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="7c5969cfd20cdfeded8dc02ae2305f809d2034b32ccfe8da7f209d7d4605bb8b"
SHOW="15032cccc0c24c0ce0238416e7d63fe9f5ca64e75d2e3019f81b37a6df3fddaa"
KEY="VITORIA_GALERIA_ALTA"
TERRACE="VITORIA_RUINAS"
SUMMIT="VITORIA_MIRANTE"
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

raw=Path(__file__).with_name("vitoria-alta-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW and g["source_profile"]=="victory_road_mode"
assert g["identity"]["id"]==5162 and g["native_size"]==[31,21] and g["proposed_size"]==[52,45]
assert g["new_warps"]==0 and g["no_new_jump"] and g["encounter_table_remains"]=="Cave,18"
p,u=(g["ports"][label] for label in ("terraco","mirante"))
assert (p["e"],p["peer"],p["peer_e"],p["in_gate"],p["out_gate"])==(1,5164,2,"upper_open?",None)
assert (u["e"],u["peer"],u["peer_e"],u["in_gate"],u["out_gate"])==(2,5163,1,None,None)
assert p["draft"]==[[6,32],[6,31]] and u["draft"]==[[46,18],[46,19]]
a=g["actor"]
for mode,field,(w,h),count,steps in (("native","native_walkable",(31,21),208,34),
                                    ("draft","proposed_walkable",(52,45),515,52)):
    pairs=[tuple(map(tuple,port[mode])) for port in (p,u)]
    actor=tuple(a[mode])
    f=set(map(tuple,g[field]))
    occupied={pairs[0][0],pairs[1][0],actor}
    assert len(f)==len(g[field])==count+3 and all(0<=x<w and 0<=y<h for x,y in f)
    assert len(occupied)==3 and occupied<=f and all(s in adj(t) for t,s in pairs)
    dry=f-occupied
    out,back=[walk(dry,s) for t,s in pairs]
    rec=g["stats"][mode]
    assert len(out)==len(back)==count==rec["connected"]
    assert [out[pairs[1][1]],back[pairs[0][1]]]==rec["roundtrip"]==[steps,steps]
    contact=tuple(rec["raul"]["stand"])
    assert contact in adj(actor) and [out[contact],back[contact]]==rec["raul"]["steps"]

src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_victory_road as vr
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5162]==g["identity"] and rows[5164]["symbol"]==TERRACE and rows[5163]["symbol"]==SUMMIT
v=bundle.opening_layouts(victory_road_mode=True)
assert set(v[KEY]["links"])=={TERRACE,SUMMIT}
for peer,port in ((TERRACE,p),(SUMMIT,u)):
    for here,there,k,n in ((KEY,peer,"native","e"),(peer,KEY,"peer_native","peer_e")):
        links=v[here]["links"]
        nums={l:r.get("event",i) for i,(l,r) in enumerate(sorted(links.items()),1)}
        assert nums[there]==port[n] and [links[there]["trigger"],links[there]["standing"]]==port[k]
z=v[KEY]["local_tile_slots"]
assert len(z)==21 and all(len(row)==31 for row in z)
tiles={(x,y) for y,row in enumerate(z) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
assert tiles|{tuple(p["native"][0]),tuple(u["native"][0])}==set(map(tuple,g["native_walkable"]))
assert vr.ACTIONS[KEY]==((a["e"],tuple(a["native"]),a["name"],a["callback"]),)==((5001,(12,11),"VICTORY_RAUL","ace(:raul)"),)
assert sum(row[0] for row in vr.CAVE[KEY])==100
assert {k:r[0] for k,r in vr.GATES.items()}=={("PORTICO_R21_R22","VITORIA_ENTRADA"):"entry",(TERRACE,KEY):"upper"}
rb=(Path(vr.__file__).parent/vr.RUNTIME).read_text(encoding="utf-8")
assert all(k in rb for k in ('entry_open? && version','kalos_victory_rival_variant','kalos_victory_rival_won','VARIANTS[local["starter"]]'))
print("KALOS_VITORIA_ALTA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5162,geometry_sha256=FIX,preview_sha256=SHOW,dry=[208,515],steps=[34,52],
    peers=[5164,5163],guards_unchanged=True,new_warps=0,native=False,integrated=False)))
