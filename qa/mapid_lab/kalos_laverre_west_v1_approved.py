"""Detached QA for Map5073, no game assets mounted."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="dec2cc628a9e557c67d4bc95ac94536b0b1ec2dd2dbebaa7c6f521167a7425e7"
SHOW="9a590a9d1aba5f691679d2f80e6d563fe10efaf56ce18de6d7a324cf513970d2"
KEY="LAVERRE_ALA_OESTE"
PEERS={"V":"LAVERRE_GINASIO","L":"LAVERRE_ALA_LESTE"}
ROLES=[(3301,[7,8],"battle(:blossom)"),(3302,[14,7],"battle(:kali)"),(3303,[5,5],"seal(:west)")]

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
    raw=Path(__file__).with_name("laverre-west-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["ports"];actors=g["actors"]
    assert g["map"]==5073 and g["no_other_transfers"] and g["art_changes_floor_position_only_as_private_proposal"]
    assert g["native_size"]==[21,17] and g["art_size"]==[43,20]
    assert [p[k]["peer"] for k in PEERS]==[5077,5072]
    assert [p[k]["art"] for k in PEERS]==[[[9,19],[9,18]],[[42,12],[41,12]]]
    assert [(o["event"],o["source"],o["handler"]) for o in actors.values()]==ROLES
    for mode,size,count,length,tag in (("source","native_size",127,19,"source"),("art","art_size",254,38,"preview")):
        w,h=g[size];f=set(map(tuple,g["floor_"+mode]));(at,a),(bt,b)=[tuple(map(tuple,p[k][mode])) for k in PEERS]
        positions={k:tuple(o[mode]) for k,o in actors.items()};occupied={at,bt,*positions.values()}
        assert len(f)==len(g["floor_"+mode])==count+5 and len(occupied)==5 and occupied<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert a in adj(at) and b in adj(bt)
        border={q for q in f if q[0] in (0,w-1) or q[1] in (0,h-1)}
        assert border==({at,bt} if mode=="art" else {at})
        dry=f-occupied;u,v=walk(dry,a),walk(dry,b)
        assert len(u)==len(v)==count and u[b]==v[a]==length
        for k,pos in positions.items():
            assert [min(y[q] for q in adj(pos) if q in y) for y in (u,v)]==g["metrics"][tag]["approach_stations_from_each_door"][k]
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
    assert reg["source"]==PIN and rows[5073]["symbol"]==KEY
    assert [rows[5073][k] for k in ("width","height","palette_role")]==[21,17,"7"]
    v=bundle.opening_layouts(laverre_gym_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==17 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["floor_source"]))
    for label,symbol in PEERS.items():
        o=g["ports"][label];a,b=m["links"][symbol],v[symbol]["links"][KEY]
        assert rows[o["peer"]]["symbol"]==symbol
        assert [a["trigger"],a["standing"]]==o["source"]
        assert [b["trigger"],b["standing"]]==o["peer_source"]
        if "peer_event" in o:
            assert b["event"]==o["peer_event"]
    assert [(e,list(p),cb) for e,p,_,cb in gym.ACTIONS[KEY]]==ROLES
    rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("challengers.all?","SEALS.values.all?","TRAINERS.values.all?","native_win?"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LAVERRE_WEST_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5073,preview_sha256=SHOW,native_dims=[21,17],draft_dims=[43,20],connected=[127,254],
            steps=[19,38],peers=[5077,5072],roles=[3301,3302,3303],seal_guard_unchanged=True,
            direct_valerie=False,new_warps=0,events_changed=0,native=False,integrated=False)))
