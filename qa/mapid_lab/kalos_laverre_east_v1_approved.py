"""Detached QA for the approved Laverre east geometry and pinned source."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="ca6aa37fd4a1de28ef5f94fcc9dfb44abcc5db35b7cef0e588e52cf3e20ca3ec"
SHOW="4adc272e58243e89a6b7fd7859d2d2ce997c36dc4f35ff11259eece159a9c577"
KEY="LAVERRE_ALA_LESTE"
PEERS={"V":"LAVERRE_GINASIO","O":"LAVERRE_ALA_OESTE","A":"LAVERRE_VALERIE"}
ROLES=[(3301,[7,8],"battle(:linnea)"),(3302,[14,7],"battle(:katherine)"),(3303,[16,5],"seal(:east)")]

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
    raw=Path(__file__).with_name("laverre-east-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["ports"];actors=g["actors"]
    assert g["map"]==5072 and g["same_guard_logic"] and g["no_new_events_or_transfer"]
    assert g["native_size"]==[21,17] and g["art_size"]==[43,21]
    assert [p[k]["peer"] for k in PEERS]==[5077,5073,5078]
    assert [p[k]["art"] for k in PEERS]==[[[32,20],[32,19]],[[0,12],[1,12]],[[21,1],[21,2]]]
    assert [(o["event"],o["source"],o["handler"]) for o in actors.values()]==ROLES
    for field,mode,size,n,steps,tag in (
        ("native","source","native_size",140,[15,20,15],"source"),
        ("proposed","art","art_size",281,[38,28,30],"preview"),
    ):
        w,h=g[size];f=set(map(tuple,g[field]));pairs=[tuple(map(tuple,p[k][mode])) for k in PEERS]
        NPC=[tuple(o[mode]) for o in actors.values()];occupied={*(a for a,b in pairs),*NPC}
        assert len(f)==len(g[field])==n+6 and len(occupied)==6 and occupied<=f
        assert all(0<=x<w and 0<=y<h for x,y in f) and all(b in adj(a) for a,b in pairs)
        rim={q for q in f if q[0] in (0,w-1) or q[1] in (0,h-1)}
        assert rim==({pairs[0][0],pairs[1][0]} if mode=="art" else {pairs[0][0]})
        dry=f-occupied;stands=[b for a,b in pairs];d=[walk(dry,b) for b in stands]
        assert all(len(x)==n for x in d)
        for (i,j),length in zip(((0,1),(0,2),(1,2)),steps):
            assert d[i][stands[j]]==d[j][stands[i]]==length
        assert [[min(x[q] for q in adj(pos) if q in x) for pos in NPC] for x in d]==g["metrics"][tag]["approach"]
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_laverre_gym as gym
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,gym,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5072]["symbol"]==KEY
    assert [rows[5072][k] for k in ("width","height","palette_role")]==[21,17,"7"]
    v=bundle.opening_layouts(laverre_gym_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==17 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native"]))
    for label,symbol in PEERS.items():
        o=g["ports"][label];a,b=m["links"][symbol],v[symbol]["links"][KEY]
        assert rows[o["peer"]]["symbol"]==symbol
        assert [a["trigger"],a["standing"]]==o["source"] and [b["trigger"],b["standing"]]==o["peer_source"]
        if "peer_event" in o:
            assert b["event"]==o["peer_event"]
    assert [(e,list(p),cb) for e,p,_,cb in gym.ACTIONS[KEY]]==ROLES
    assert gym.GATES[(KEY,PEERS["A"])][0]=="arena"
    rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("BlueKalosLaverreTrail.route_open?","challengers.all?","SEALS.values.all?","TRAINERS.values.all?","native_win?"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LAVERRE_EAST_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5072,preview_sha256=SHOW,native_dims=[21,17],draft_dims=[43,21],connected=[140,281],
            draft_steps=[38,28,30],peers=[5077,5073,5078],roles=[3301,3302,3303],valerie_guard_unchanged=True,
            new_warps=0,events_changed=0,native=False,integrated=False)))
