"""Map5077 detached QA; the redesign is not mounted."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="922b5f641268be420cee1c86032c42a230a3fa1f27489ede2a0ca0f52f4cc96f"
SHOW="543dd9a205a9889fe459206b85dd6354a3e3e37974ca4b4bd57eb95b007e0de5"
KEY="LAVERRE_GINASIO"
PEERS={"P":"LAVERRE_CENTRO","O":"LAVERRE_ALA_OESTE","L":"LAVERRE_ALA_LESTE"}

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
    raw=Path(__file__).with_name("laverre-lobby-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["ports"];guide=g["guide"]
    assert g["map"]==5077 and g["source_unchanged"] and g["new_edges"]==0 and not g["Valerie_direct"]
    assert g["source_size"]==[21,16] and g["preview_size"]==[29,16]
    assert [(o["event"],o["peer"]) for o in p.values()]==[(1,5074),(2,5073),(3,5072)]
    assert [guide[k] for k in ("event","source","name","script")]==[3301,[10,9],"KALOS_FAIRY_GUIDE","guide"]
    for floor,mode,size,count,paths,dist in (
        ("native","source","source_size",218,[15,15,22],[4,9,9]),
        ("art","art","preview_size",210,[18,18,20],[4,12,12]),
    ):
        w,h=g[size];f=set(map(tuple,g["floor"][floor]))
        endpoints=[tuple(map(tuple,p[k][mode])) for k in PEERS]
        actor=tuple(guide[mode]);occupied={actor,*(a for a,b in endpoints)}
        assert len(f)==len(g["floor"][floor])==count+4 and len(occupied)==4 and occupied<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert all(b in adj(a) for a,b in endpoints)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={endpoints[0][0]}
        dry=f-occupied;stands=[b for a,b in endpoints];d=[walk(dry,b) for b in stands]
        assert all(len(a)==count for a in d)
        for (i,j),n in zip(((0,1),(0,2),(1,2)),paths):
            assert d[i][stands[j]]==d[j][stands[i]]==n
        assert [min(a[v] for v in adj(actor) if v in a) for a in d]==dist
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
    assert reg["source"]==PIN and rows[5077]["symbol"]==KEY
    assert [rows[5077][k] for k in ("width","height","palette_role")]==[21,16,"7"]
    v=bundle.opening_layouts(laverre_gym_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==16 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["floor"]["native"]))
    for label,symbol in PEERS.items():
        p=g["ports"][label];a,b=m["links"][symbol],v[symbol]["links"][KEY]
        assert rows[p["peer"]]["symbol"]==symbol
        assert [a["trigger"],a["standing"]]==p["source"] and a["event"]==p["event"]
        assert [b["trigger"],b["standing"]]==p["peer_source"]
        if label=="P":
            assert b["event"]==p["peer_event"]
    assert gym.ACTIONS[KEY]==((3301,(10,9),"KALOS_FAIRY_GUIDE","guide"),)
    assert gym.GATES[(PEERS["P"],KEY)][0]=="gym"
    rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
    assert "BlueKalosLaverreTrail.route_open?" in rb and "SEALS.values.all?" in rb

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LAVERRE_LOBBY_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5077,preview_sha256=SHOW,native_dims=[21,16],draft_dims=[29,16],connected=[218,210],
            draft_paths=[18,18,20],peers=[5074,5073,5072],guide=3301,gate_unchanged=True,
            direct_valerie=False,new_warps=0,events_changed=0,native=False,integrated=False)))
