"""Detached Map5153 approved geometry verification."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="6c4f8e5c1040d4a402834ad8ffe2cd9ee531bd693a80f35505b3399fa6fc4d50"
SHOW="99057cae769949732b4b7899a20e81224f7efdeaba4e36670a2585e300b406c1"
KEY, PEER="TORRE_PRISMA_ARENA","TORRE_PRISMA_QUIZ"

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
    raw=Path(__file__).with_name("prism-arena-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["native_and_proposed_port"];c=g["native_and_proposed_clemont"]
    assert g["map"]==5153 and g["original_unmodified"] and g["no_added_ports"]
    assert g["source_native_size"]==[21,17] and g["visual_proposed_size"]==[40,28]
    assert [p[k] for k in ("event","peer","peer_event","peer_approved_art")]==[1,5155,2,[[36,8],[36,9]]]
    assert [c[k] for k in ("event","native","name","callback")]==[2901,[10,4],"KALOS_LEADER_CLEMONT","clemont"]
    for mode,kind,size,count,length in (
        ("native","native_tiles","source_native_size",135,10),
        ("art","proposed_tiles","visual_proposed_size",511,15),
    ):
        w,h=g[size];f=set(map(tuple,g[kind]));t,a=map(tuple,p[mode]);cpos=tuple(c[mode]);occupied={t,cpos}
        assert len(f)==len(g[kind])==count+2 and len(occupied)==2 and occupied<=f and a in adj(t)
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={t}
        dry=f-occupied;d=walk(dry,a)
        contacts={str(n):d[n] for n in adj(cpos) if n in d}
        assert len(d)==count and min(contacts.values())==length
        assert contacts==g["metrics"][mode]["adult_approaches"]
        if mode=="art":
            stairs=set(map(tuple,g["proposed_front_stairs"]))
            assert stairs<=dry and not f.intersection(map(tuple,g["stage_walls_not_walkable"]))
            podium={(x,y) for x,y in f if 12<=x<=27 and 7<=y<=16}
            lip={q for q in podium if any(n in f-podium for n in adj(q))}
            assert lip and lip<=stairs and not any(n in walk(dry-stairs,a) for n in adj(cpos))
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
    assert reg["source"]==PIN and rows[5153]["symbol"]==KEY and rows[5155]["symbol"]==PEER
    assert [rows[5153][k] for k in ("width","height","palette_role")]==[21,17,"7"]
    assert KEY not in bundle.opening_layouts(lumiose_north_mode=True)
    v=bundle.opening_layouts(prism_tower_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==17 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_tiles"]))
    p=g["native_and_proposed_port"];a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["native"] and a.get("event",1)==1
    assert [b["trigger"],b["standing"]]==p["peer_native"] and b["event"]==2
    assert prism.ACTIONS[KEY]==((2901,(10,4),"KALOS_LEADER_CLEMONT","clemont"),)
    assert prism.GATES[(PEER,KEY)][0]=="arena"
    rb=(Path(prism.__file__).parent/prism.RUNTIME).read_text(encoding="utf-8")
    assert all(s in rb for s in ("CORRECT.each_index.all?","BlueKalosPowerGenerator.power_online?",
        "native_win?(:BLUE_KALOS_PRISM_LEADER","BlueRegions.award","THUNDERBOLT","prism_tm24_received"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_PRISM_ARENA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5153,preview_sha256=SHOW,native_dims=[21,17],draft_dims=[40,28],connected=[135,511],
            steps_to_clemont=[10,15],peer=5155,clemont=2901,only_front_stairs=True,
            gate_and_rewards_unchanged=True,new_warps=0,events_changed=0,native=False,integrated=False)))
