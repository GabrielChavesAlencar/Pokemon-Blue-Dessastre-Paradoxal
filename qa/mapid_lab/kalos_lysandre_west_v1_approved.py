"""Validate the approved Kalos West Wing projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="1902753dd2d7e5889a0a9473298bc8049a4e6f87e780c7a80e7c01b66f349757"
SHOW="ac81776029de80ab7c34d8d219d5d8e1d87822d1508508007dfaf089908db25a"
KEY="LYSANDRE_ALA_OESTE"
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
    raw=Path(__file__).with_name("lysandre-west-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    p=g["only_port"]
    actors=g["actor"]
    assert g["identity"]["id"]==5101 and g["dimensions_V1"]==[28,24] and g["rules_unchanged"]
    assert p==dict(event=1,native=[[21,12],[20,12]],V1_art=[[26,18],[25,18]],peer=5102,peer_event=2,
                   peer_native=[[2,10],[3,10]],peer_approved_V2=[[1,16],[2,16]])
    assert [v[0] for v in actors.values()]==list(range(4201,4203))
    for mode,w,h,idx,clear,steps in (
        ("native",23,17,1,117,[15,13]),("draft",28,24,2,304,[21,21])
    ):
        f=set(map(tuple,g[mode+"_floor"]))
        portal,stand=map(tuple,p["V1_art" if mode=="draft" else mode])
        cells=[tuple(v[idx]) for v in actors.values()]
        blocked={portal,*cells}
        assert len(blocked)==3 and blocked<=f and len(f)==len(g[mode+"_floor"])==clear+3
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
    assert reg["source"]==PIN and rows[5101]==g["identity"] and rows[5102]["symbol"]==PEER
    v=bundle.opening_layouts(lysandre_wings_mode=True)
    m=v[KEY]
    p=g["only_port"]
    z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==17 and all(len(r)==23 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_floor"]))
    a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["native"] and number(m["links"],PEER)==p["event"]
    assert [b["trigger"],b["standing"]]==p["peer_native"] and number(v[PEER]["links"],KEY)==p["peer_event"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in wings.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actor"].values()]
    rb=(Path(wings.__file__).parent/wings.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("[:aliana]", "wing_keys?(local)", "won?(local, :mable)", "local[LIFT_KEY]"))
    assert wings.GATES[(PEER,"LYSANDRE_B2")][0]=="elevator"

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LYSANDRE_WEST_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5101,preview_sha256=SHOW,native_dims=[23,17],draft_dims=[28,24],connected=[117,304],
            draft_reaches=[21,21],return_map=5102,new_warps=0,native=False,integrated=False)))
