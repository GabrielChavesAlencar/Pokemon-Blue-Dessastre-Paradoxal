"""Check approved League lobby V1 geometry against the pinned source, without mounting."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="f6f62bd4eba2f8dddd2bcf048f9fd2d77a48ddd919bdc6d12e7ecc9d47921f48"
SHOW="14e14c72d23f177b12becbad2d7dbd94ab0d94ef7c891d9ec796dc4d542bf49f"
KEY="LIGA_KALOS_VESTIBULO"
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

raw=Path(__file__).with_name("liga-recepcao-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()==FIX
g=json.loads(raw)
assert g["source_pin"]==PIN and g["comparison_sha256"]==SHOW and g["native_gate_notes"]["no_new_warps"]
assert g["identity"]["id"]==5086 and g["native_size"]==[29,20] and g["proposed_size"]==[44,67]
names=[SUMMIT,*("LIGA_KALOS_"+v for v in ("MALVA","SIEBOLD","WIKSTROM","DRASNA","DIANTHA"))]
ps=list(g["ports"].values())
assert [p["e"] for p in ps]==list(range(1,7))
assert [p["peer"] for p in ps]==[5163,5083,5085,5087,5081,5080]
assert [p["peer_e"] for p in ps]==[2,1,1,1,1,1]
assert [p["introduced_in"] for p in ps]==["entry","entry","entry","wings","wings","diantha"]
assert [p["in_gate"] for p in ps]==["lobby_open?",None,None,None,None,None]
assert [p["out_gate"] for p in ps]==[None]+["BlueKalosLeagueEntry.room_open?"]*2+["BlueKalosLeagueWings.room_open?"]*2+["BlueKalosLeagueDiantha.arena_open?"]
assert ps[0]["peer_approved_visual"]==[[27,6],[27,8]]
src=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN
sys.path.insert(0,str(src/"scripts/regions"))
import kalos_opening_bundle as bundle
import kalos_opening_terrain as terrain
import kalos_league_entry as entry
import kalos_league_wings as wings
import kalos_league_diantha as diantha
reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
rows={m["id"]:m for m in reg["maps"]}
assert reg["source"]==PIN and rows[5086]==g["identity"]
assert [rows[p["peer"]]["symbol"] for p in ps]==names
for profile,n,expected in (("entry",3,[212,1335]),("wings",5,[214,1338]),("diantha",6,[217,1339])):
    v=bundle.opening_layouts(**{"league_"+profile+"_mode":True})
    assert set(v[KEY]["links"])==set(names[:n])
    for peer,p in zip(names[:n],ps[:n],strict=True):
        for here,there,k,knum in ((KEY,peer,"native","e"),(peer,KEY,"peer_native","peer_e")):
            links=v[here]["links"]
            numbers={l:a.get("event",i) for i,(l,a) in enumerate(sorted(links.items()),1)}
            assert numbers[there]==p[knum] and [links[there]["trigger"],links[there]["standing"]]==p[k]
    for i,(field,mode,(w,h)) in enumerate((("native","native",(29,20)),("proposed","draft",(44,67)))):
        f=set(map(tuple,g[field+"_walkable_base"]))
        if n>=5: f.update(map(tuple,g[field+"_wings_added"]))
        if n>=6: f.update(map(tuple,g[field+"_diantha_added"]))
        pairs=[tuple(map(tuple,p[mode])) for p in ps[:n]]
        axes=[tuple(a[mode]) for a in g["actors"]]
        occupied={*(t for t,s in pairs),*axes}
        assert len(occupied)==n+3 and occupied<=f and all(s in adj(t) for t,s in pairs)
        assert all(0<=x<w and 0<=y<h for x,y in f)
        dry=f-occupied
        ds=[walk(dry,s) for t,s in pairs]
        rec=g["stats"][profile][mode]
        assert {len(d) for d in ds}=={expected[i]} and rec["connected"]==expected[i]
        assert [ds[0][s] for t,s in pairs[1:]]==rec["entry_to_ports"]==[d[pairs[0][1]] for d in ds[1:]]
        for a,pos in zip(g["actors"],axes,strict=True):
            contact=rec["actors"][a["role"]]
            near=tuple(contact["near"])
            assert near in adj(pos) and ds[0][near]==contact["steps"]
        if mode=="native":
            slots=v[KEY]["local_tile_slots"]
            assert len(slots)==h and all(len(row)==w for row in slots)
            placed={(x,y) for y,row in enumerate(slots) for x,t in enumerate(row) if t==terrain.INDOOR["floor"]}
            assert placed|{t for t,s in pairs}==f

assert entry.ACTIONS[KEY]==tuple((a["e"],tuple(a["native"]),a["name"],a["callback"]) for a in g["actors"])
assert {e:r[0] for e,r in entry.GATES.items()}=={(SUMMIT,KEY):"lobby",(KEY,names[1]):"room",(KEY,names[2]):"room"}
assert set(wings.GATES)=={(KEY,names[3]),(KEY,names[4])} and diantha.GATE==(KEY,names[5])
er,wr,dr=[(Path(mod.__file__).parent/mod.RUNTIME).read_text(encoding="utf-8") for mod in (entry,wings,diantha)]
assert all(x in er for x in ("BlueKalosVictoryRoad.badges_ready?","BlueKalosVictoryRoad.upper_open?",'record["status"] == "active"'))
assert all(x in wr for x in ("BlueKalosLeagueEntry.room_open?","BlueKalosLeagueEntry::CHAMBER_KEYS.all?","ready? && defined?"))
assert "ready? && defined?(BlueKalosLeagueWings) && BlueKalosLeagueWings.all_rooms_clear?" in dr
print("KALOS_LIGA_RECEPCAO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
    map=5086,geometry_sha256=FIX,preview_sha256=SHOW,dry=[[212,1335],[214,1338],[217,1339]],
    profiles=["entry","wings","diantha"],staged_doors=[3,5,6],mirante_return_free=True,guards_unchanged=True,
    new_warps=0,native=False,integrated=False)))
