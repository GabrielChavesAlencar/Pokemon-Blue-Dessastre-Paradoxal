"""Detached check for the approved dry Frost entrance on Map5052."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="1c13c34907c7e311a0aa34747197ea2b4be6280e0d2befab8d26fd585d0d7f68"
SHOW="7136a191fb83cf90638163e8b6e53451dc546a4685104f88d6502ff6faa0cf65"
KEY="FROST_ENTRADA"
PEERS={"D":"DENDEMILLE","G":"FROST_GELO"}

def adj(p):
    x,y=p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def walk(f,p):
    assert p in f
    d,q={p:0},deque([p])
    while q:
        a=q.popleft()
        for b in adj(a):
            if b in f and b not in d:
                d[b]=d[a]+1
                q.append(b)
    return d

def reach(g,f,mode,count,length,roles):
    p=g["exact_V2_ports"];ns=g["exact_V2_actors"]
    (at,a),(bt,b)=[tuple(map(tuple,p[k][mode])) for k in PEERS]
    events={k:tuple(o[mode]) for k,o in ns.items()};blocked={at,bt,*events.values()}
    assert len(f)==count+4 and len(blocked)==4 and blocked<=f and a in adj(at) and b in adj(bt)
    u,v=walk(f-blocked,a),walk(f-blocked,b)
    assert len(u)==len(v)==count and u[b]==v[a]==length
    assert {k:[min(d[q] for q in adj(o) if q in d) for d in (u,v)] for k,o in events.items()}==roles

def geometry():
    raw=Path(__file__).with_name("frost-entry-v3-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["exact_V2_ports"];ns=g["exact_V2_actors"]
    assert g["map"]==5052 and g["draft_size"]==[48,35] and g["native_size"]==[27,21]
    assert not g["applied_to_game"] and not g["new_connectivity"] and g["original_dry_only"]
    assert [o["peer"] for o in p.values()]==[5046,5053] and [a["id"] for a in ns.values()]==[3801,3802]
    assert [p[k]["art"] for k in PEERS]==[[[18,34],[18,33]],[[29,12],[28,12]]]
    f=set(map(tuple,g["exact_V2_dry_floor"]));assert len(f)==len(g["exact_V2_dry_floor"])==367
    assert all(0<=x<48 and 0<=y<35 for x,y in f)
    assert {(x,y) for x,y in f if x in (0,47) or y in (0,34)}=={(18,34)}
    reach(g,f,"art",363,31,{"O":[19,20],"M":[25,4]})
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_frost_cavern as frost
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,frost,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5052]["symbol"]==KEY
    assert [rows[5052][k] for k in ("width","height","palette_role")]==[27,21,"36"]
    v=bundle.opening_layouts(frost_cavern_mode=True);m=v[KEY];z=m["local_tile_slots"]
    p=g["exact_V2_ports"];actors=g["exact_V2_actors"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==21 and all(len(r)==27 for r in z)
    for k,sym in PEERS.items():
        o=p[k];a,b=m["links"][sym],v[sym]["links"][KEY]
        assert rows[o["peer"]]["symbol"]==sym
        assert [a["trigger"],a["standing"]]==o["src"] and a["event"]==o["event"]
        assert [b["trigger"],b["standing"]]==o["peer_src"]
        if "peer_event" in o:
            assert {target:e.get("event",i) for i,(target,e) in enumerate(sorted(v[sym]["links"].items()),1)}[KEY]==o["peer_event"]
    assert [(n,list(xy),name,cb) for n,xy,name,cb in frost.ACTIONS[KEY]]==[
        (o["id"],o["src"],o["name"],o["handler"]) for o in actors.values()]
    f={(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}
    reach(g,f,"src",164,30,{"O":[8,20],"M":[22,6]})
    src=Path(frost.__file__).read_text(encoding="utf-8")
    rb=(Path(frost.__file__).parent/frost.RUNTIME).read_text(encoding="utf-8")
    assert "ice = ICE_CELLS if area == ICE_AREA else set()" in src and "BlueKalosFrostCavern.open?" in src
    assert "BlueKalosDendemille.open?" in rb

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FROST_ENTRY_APPROVED_V3_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5052,preview_sha256=SHOW,native_dims=[27,21],draft_dims=[48,35],connected=[164,363],
            steps=[30,31],peers=[5046,5053],actors=[3801,3802],dry_entrance=True,
            new_warps=0,events_changed=0,native=False,integrated=False)))
