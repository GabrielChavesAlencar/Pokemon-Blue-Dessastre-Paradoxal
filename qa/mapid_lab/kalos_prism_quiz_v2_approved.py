"""Detached approval check of Quiz V2 and pinned source. No game mount."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN = "20205a1ef79766b783b72add9989741ad46c3888"
FIX = "ba1f3527e107d7c169e80f038b6183dae48e7be3ae91c1215bf11c6f2b9f0564"
SHOW = "7361000a7fdf12e637ce94b4dc55efdc05f520fd908dcec1729ff54163dc6fe9"
KEY = "TORRE_PRISMA_QUIZ"
PEERS = {"R":"TORRE_PRISMA_ENTRADA","A":"TORRE_PRISMA_ARENA"}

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
    raw=Path(__file__).with_name("prism-quiz-v2-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["native_ports_with_projected_markers"];roles=g["Bonnie_native_with_projected_markers"]
    assert g["map"]==5155 and not g["source_changed"] and g["same_guards"] and g["new_transfer"]==0
    assert g["native_size"]==[30,25] and g["art_size"]==[42,33]
    assert [(a["event"],a["peer"],a["peer_event"]) for a in p.values()]==[(1,5154,2),(2,5153,1)]
    assert [x[:3] for x in roles]==[[2901,[7,18],0],[2902,[22,15],1],[2903,[8,9],2],[2904,[22,5],3]]
    for mode,idx,count,length,approaches in (
        ("native",1,286,29,[[11,15,19,33],[28,28,12,8]]),
        ("art",3,561,37,[[14,15,21,21],[33,20,26,14]]),
    ):
        w,h=g[mode+"_size"];f=set(map(tuple,g[mode+"_floor"]));positions=[tuple(x[idx]) for x in roles]
        (at,a),(bt,b)=[tuple(map(tuple,p[k][mode])) for k in PEERS]
        blocked={at,bt,*positions}
        assert len(f)==len(g[mode+"_floor"])==count+6 and len(blocked)==6 and blocked<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert a in adj(at) and b in adj(bt)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={at}
        u,v=walk(f-blocked,a),walk(f-blocked,b)
        assert len(u)==len(v)==count and u[b]==v[a]==length
        assert [[min(j[q] for q in adj(pos) if q in j) for pos in positions] for j in (u,v)]==approaches
        if mode=="art":
            assert len(g["scenic_cabins"])==105 and not f.intersection(map(tuple,g["scenic_cabins"]))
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
    assert reg["source"]==PIN and rows[5155]["symbol"]==KEY
    assert [rows[5155][k] for k in ("width","height","palette_role")]==[30,25,"7"]
    assert KEY not in bundle.opening_layouts(lumiose_north_mode=True)
    v=bundle.opening_layouts(prism_tower_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert len(z)==25 and all(len(r)==30 for r in z) and set(m["links"])==set(PEERS.values())
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r)
            if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_floor"]))
    for label,symbol in PEERS.items():
        o=g["native_ports_with_projected_markers"][label];a,b=m["links"][symbol],v[symbol]["links"][KEY]
        assert rows[o["peer"]]["symbol"]==symbol
        assert [a["trigger"],a["standing"]]==o["native"] and a["event"]==o["event"]
        assert [b["trigger"],b["standing"]]==o["peer_native"] and b.get("event",1)==o["peer_event"]
    actions=prism.ACTIONS[KEY]
    assert [(e,list(xy)) for e,xy,_,cb in actions]==[(e,xy) for e,xy,_,_ in g["Bonnie_native_with_projected_markers"]]
    assert prism.GATES[(PEERS["R"],KEY)][0]=="entry" and prism.GATES[(KEY,PEERS["A"])][0]=="arena"
    rb=(Path(prism.__file__).parent/prism.RUNTIME).read_text(encoding="utf-8")
    assert "BlueKalosPowerGenerator.power_online?" in rb and "CORRECT.each_index.all?" in rb

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_PRISM_QUIZ_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5155,preview_sha256=SHOW,native_dims=[30,25],draft_dims=[42,33],connected=[286,561],
            steps=[29,37],peers=[5154,5153],bonnie_stations=4,power_and_quiz_guard_unchanged=True,
            scenic_walkable=0,new_warps=0,events_changed=0,native=False,integrated=False)))
