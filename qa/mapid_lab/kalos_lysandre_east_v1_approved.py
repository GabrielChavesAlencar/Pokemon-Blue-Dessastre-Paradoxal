"""Validate the approved Kalos East Wing projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="9c1663b1655a73a25ccd5f77b29688c08243c18afcf09d7d9161ca8f6f73e8ef"
SHOW="365ecf1613ac9b7ca080526e819d22645587b3768b5a0ef277a75c183393d023"
KEY="LYSANDRE_ALA_LESTE"
PEER="LYSANDRE_B1"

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

def number(links,key):
    return {t:p.get("event",i) for i,(t,p) in enumerate(sorted(links.items()),1)}[key]

def geometry():
    raw=Path(__file__).with_name("lysandre-east-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    p=g["port"]
    actors=g["actors"]
    assert g["identity"]["id"]==5100 and g["draft_dims"]==[36,34] and g["no_gates_actors_and_transfers_added"]
    assert p==dict(event=1,native=[[2,15],[3,15]],draft=[[1,28],[2,28]],peer=5102,peer_event=3,
                   peer_native=[[24,10],[23,10]],peer_approved_V2=[[37,16],[36,16]])
    assert [v[0] for v in actors.values()]==list(range(4201,4206))
    for mode,w,h,idx,clear,steps in (
        ("native",25,19,1,145,[8,16,22,17,20]),("draft",36,34,2,454,[13,26,37,32,37])
    ):
        f=set(map(tuple,g[mode+"_floor"]))
        portal,stand=map(tuple,p[mode])
        cells=[tuple(v[idx]) for v in actors.values()]
        blocked={portal,*cells}
        assert len(blocked)==6 and blocked<=f and len(f)==len(g[mode+"_floor"])==clear+6
        assert all(0<=x<w and 0<=y<h for x,y in f) and not any(x in (0,w-1) or y in (0,h-1) for x,y in f)
        assert stand in adj(portal)
        dry=f-blocked
        d=walk(dry,stand)
        assert len(d)==clear
        closest=[min((d[q],q) for q in adj(a) if q in d) for a in cells]
        assert [v[0] for v in closest]==steps
        assert all(walk(dry,q)[stand]==n for n,q in closest)
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_lysandre_wings as wings
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,wings,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5100]==g["identity"] and rows[5102]["symbol"]==PEER
    v=bundle.opening_layouts(lysandre_wings_mode=True)
    m=v[KEY]
    p=g["port"]
    z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==19 and all(len(r)==25 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_floor"]))
    a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["native"] and number(m["links"],PEER)==p["event"]
    assert [b["trigger"],b["standing"]]==p["peer_native"] and number(v[PEER]["links"],KEY)==p["peer_event"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in wings.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    rb=(Path(wings.__file__).parent/wings.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("[:celosia, :bryony]", "wing_keys?(local)", "won?(local, :mable)", "local[LIFT_KEY]"))
    assert wings.GATES[(PEER,"LYSANDRE_B2")][0]=="elevator"

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LYSANDRE_EAST_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5100,preview_sha256=SHOW,native_dims=[25,19],draft_dims=[36,34],connected=[145,454],
            draft_reaches=[13,26,37,32,37],return_map=5102,new_warps=0,native=False,integrated=False)))
