"""Detached QA for the approved geometry, no game mounting."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN = "20205a1ef79766b783b72add9989741ad46c3888"
FIX = "630c918c9fa8b5ac08ecd1c106d960d08ab4275c2e887bb48160dc277d0690b1"
SHOW = "1afb482ab0099a617b79f110a295a9debac75f84f142338431074974dfead0cd"
KEY = "TORRE_PRISMA_ENTRADA"
PEERS = {"N":"LUMIOSE_NORTE","Q":"TORRE_PRISMA_QUIZ"}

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
    raw=Path(__file__).with_name("prism-lobby-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["native_ports"];guide=g["guide"]
    assert g["map"]==5154 and g["size_native"]==[19,15] and g["size_proposed"]==[38,31] and g["same_guards"]
    assert g["reference_model_projected_size"]==[2560,2109] and g["not_metric_plan"]
    assert [(a["eid"],a["peer"],a["peer_event"]) for a in p.values()]==[(1,5097,4),(2,5155,1)]
    assert [p[k]["art"] for k in PEERS]==[[[18,30],[18,29]],[[18,13],[18,14]]]
    assert guide["event"]==2901 and guide["native"]==[7,6]
    for key,size,mode,tag,count,length,guide_d in (
        ("source_tiles","size_native","native","source",169,8,[8,2]),
        ("draft_tiles","size_proposed","art","art",425,15,[19,6]),
    ):
        w,h=g[size];f=set(map(tuple,g[key]))
        (at,a),(bt,b)=[tuple(map(tuple,p[k][mode])) for k in PEERS]
        gn=tuple(guide[mode]);blocked={at,bt,gn}
        assert len(f)==len(g[key])==count+3 and len(blocked)==3 and blocked<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert a in adj(at) and b in adj(bt)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={at}
        u,v=walk(f-blocked,a),walk(f-blocked,b)
        assert len(u)==len(v)==count and u[b]==v[a]==length
        assert [min(j[n] for n in adj(gn) if n in j) for j in (u,v)]==guide_d
        if mode=="art":
            assert not f.intersection(map(tuple,g["faux_niches_closed"]))
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_prism_tower as prism
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,prism,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5154]==g["source"]["registry"]
    assert KEY not in bundle.opening_layouts(lumiose_north_mode=True)
    layouts=bundle.opening_layouts(prism_tower_mode=True);m=layouts[KEY];z=m["local_tile_slots"]
    assert len(z)==15 and all(len(r)==19 for r in z) and set(m["links"])==set(PEERS.values())
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r)
            if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["source_tiles"]))
    for label,symbol in PEERS.items():
        o=g["native_ports"][label];a,b=m["links"][symbol],layouts[symbol]["links"][KEY]
        assert rows[o["peer"]]["symbol"]==symbol
        assert [a["trigger"],a["standing"]]==o["native"] and a["event"]==o["eid"]
        assert [b["trigger"],b["standing"]]==o["peer_native"] and b.get("event",1)==o["peer_event"]
    assert prism.ACTIONS[KEY]==((2901,(7,6),"KALOS_PRISM_GUIDE","guide"),)
    assert all(prism.GATES[e][0]=="entry" for e in ((PEERS["N"],KEY),(KEY,PEERS["Q"])))
    rb=(Path(prism.__file__).parent/prism.RUNTIME).read_text(encoding="utf-8")
    assert g["source"]["ruby"].strip() in rb

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_PRISM_LOBBY_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5154,preview_sha256=SHOW,native_dims=[19,15],draft_dims=[38,31],connected=[169,425],
            steps=[8,15],peers=[5097,5155],guide=2901,power_gate_unchanged=True,scenic_sealed=True,
            new_warps=0,events_changed=0,native=False,integrated=False)))
