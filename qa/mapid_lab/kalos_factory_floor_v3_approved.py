"""Detached check for Map5051 approved geometry and pinned factory gates."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="fd64953140f45a7e88214e2c320664e8c0df162e2f9ee89a9b4bba74ea8ccdea"
SHOW="95e241cd735fe530add4aa7c50cc911e5608939cb92f259098a53f837252684a"
KEY="FABRICA_POKEBOLAS_PRODUCAO"
PEERS={"P":"FABRICA_POKEBOLAS_PATIO","E":"FABRICA_POKEBOLAS_COMANDO"}
IDS=[3401,3402,3403,3404,3405]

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

def geometry():
    raw=Path(__file__).with_name("factory-floor-v3-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["keeps_v2_port_points"];ns=g["keeps_v2_actor_points"]
    assert g["map"]==5051 and g["draft_size"]==[48,52] and g["same_outline_v2"] and g["same_native_and_proposed_actors_ports"]
    assert g["guards_unchanged"] and g["new_portals"]==0 and not g["new_movement_mechanic"]
    assert [o["peer"] for o in p.values()]==[5050,5049] and [a["id"] for a in ns.values()]==IDS
    assert [p[k]["art"] for k in PEERS]==[[[23,51],[23,50]],[[23,1],[23,2]]]
    assert len(g["reference_belt_corners"])==5 and len(g["reference_deck_centerlines_px_and_width"])==10
    assert len(g["reference_red_plates"])==2 and len(g["reference_steps"])==5
    f=set(map(tuple,g["art_floor"]));(at,a),(bt,b)=[tuple(map(tuple,p[k]["art"])) for k in PEERS]
    actors={k:tuple(o["art"]) for k,o in ns.items()};blocked={at,bt,*actors.values()}
    assert len(f)==len(g["art_floor"])==1389 and len(blocked)==7 and blocked<=f
    assert all(0<=x<48 and 0<=y<52 for x,y in f)
    assert {(x,y) for x,y in f if x in (0,47) or y in (0,51)}=={at}
    assert a in adj(at) and b in adj(bt)
    u,v=walk(f-blocked,a),walk(f-blocked,b)
    assert len(u)==len(v)==1382 and u[b]==v[a]==54
    for k,pos in actors.items():
        assert [min(z[q] for q in adj(pos) if q in z) for z in (u,v)]==g["metrics"]["approach"][k]
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_ball_factory as factory
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,factory,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5051]["symbol"]==KEY
    assert [rows[5051][k] for k in ("width","height","palette_role")]==[31,21,"7"]
    v=bundle.opening_layouts(ball_factory_mode=True);m=v[KEY];z=m["local_tile_slots"]
    p=g["keeps_v2_port_points"];actors=g["keeps_v2_actor_points"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==21 and all(len(r)==31 for r in z)
    for label,symbol in PEERS.items():
        o=p[label];a,b=m["links"][symbol],v[symbol]["links"][KEY]
        assert rows[o["peer"]]["symbol"]==symbol
        assert [a["trigger"],a["standing"]]==o["src"] and [b["trigger"],b["standing"]]==o["peer_src"]
        if "peer_event" in o:
            # The original assembler numbers ports missing an explicit event by sorted link.
            numbered={target:spec.get("event",i) for i,(target,spec)
                      in enumerate(sorted(v[symbol]["links"].items()),1)}
            assert numbered[KEY]==o["peer_event"]
    assert [(n,list(xy),label,cb) for n,xy,label,cb in factory.ACTIONS[KEY]]==[
        (o["id"],o["src"],o["name"],o["call"]) for o in actors.values()]
    f={(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}
    blocked={*(tuple(o["src"][0]) for o in p.values()),*(tuple(o["src"]) for o in actors.values())}
    a,b=[tuple(p[k]["src"][1]) for k in PEERS]
    assert len(f)==441 and blocked<=f and len(blocked)==7
    u,vv=walk(f-blocked,a),walk(f-blocked,b)
    assert len(u)==len(vv)==434 and u[b]==vv[a]==18
    assert factory.GATES[(KEY,PEERS["E"])][0]=="office"
    rb=(Path(factory.__file__).parent/factory.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("BlueKalosLaverreGym.fairy_open?","GRUNTS.all?","native_win?","def self.floor_status"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FACTORY_FLOOR_APPROVED_V3_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5051,preview_sha256=SHOW,native_dims=[31,21],draft_dims=[48,52],connected=[434,1382],
            steps=[18,54],peers=[5050,5049],actors=IDS,office_guard_unchanged=True,
            new_warps=0,events_changed=0,new_movement_mechanic=False,native=False,integrated=False)))
