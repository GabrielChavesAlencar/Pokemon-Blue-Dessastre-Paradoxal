"""Detached QA for the approved Map5049 layout."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="3256da9e8ed55168f5c222f8435184cc38f08d26326641029e2878dbb69362ca"
SHOW="c7f05e7f7ff3259c9077c3b8641bbe6a71fc0478dd1ba28b1c33a413553d3b2a"
KEY,PEER="FABRICA_POKEBOLAS_COMANDO","FABRICA_POKEBOLAS_PRODUCAO"
IDS=[3401,3402,3403,3404]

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
    raw=Path(__file__).with_name("factory-office-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["only_existing_contact"];roles=g["actors"]
    assert g["map"]==5049 and g["native_size"]==[25,15] and g["proposal_size"]==[28,22]
    assert g["guards_unchanged"] and g["no_reward_or_event_changes"] and g["true_presidency_northeast"]
    assert p["peer"]==5051 and p["peer_approved_art"]==[[23,1],[23,2]]
    assert p["src"]==[[12,14],[12,13]] and p["art"]==[[13,21],[13,20]]
    assert [o["id"] for o in roles.values()]==IDS
    for mode,field,size,tag,count in (
        ("src","source_floor","native_size","native",266),
        ("art","proposal_floor","proposal_size","preview",276),
    ):
        w,h=g[size];f=set(map(tuple,g[field]));t,a=map(tuple,p[mode])
        positions={k:tuple(o[mode]) for k,o in roles.items()};blocked={t,*positions.values()}
        assert len(f)==len(g[field])==count+5 and len(blocked)==5 and blocked<=f and a in adj(t)
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={t}
        d=walk(f-blocked,a);assert len(d)==count
        assert {k:min(d[z] for z in adj(o) if z in d) for k,o in positions.items()}==g["metrics"][tag]["approach"]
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
    assert reg["source"]==PIN and rows[5049]["symbol"]==KEY and rows[5051]["symbol"]==PEER
    assert [rows[5049][k] for k in ("width","height","palette_role")]==[25,15,"7"]
    v=bundle.opening_layouts(ball_factory_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==15 and all(len(r)==25 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["source_floor"]))
    p=g["only_existing_contact"];a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["src"] and [b["trigger"],b["standing"]]==p["peer_src"]
    assert [(n,list(xy),cb) for n,xy,_,cb in factory.ACTIONS[KEY]]==[(o["id"],o["src"],o["callback"]) for o in g["actors"].values()]
    assert factory.GATES[(PEER,KEY)][0]=="office"
    rb=(Path(factory.__file__).parent/factory.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("GRUNTS.all?","combat_complete?","office_open?","PAIR_RECEIPT","pbRegisterPartner",
        "scientist_pair","REWARDS.each","pbReceiveItem","MASTERBALL","BIGNUGGET"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FACTORY_OFFICE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5049,preview_sha256=SHOW,native_dims=[25,15],draft_dims=[28,22],connected=[266,276],
            projected_approach=[5,12,12,17],peer=5051,actors=IDS,guard_and_rewards_unchanged=True,
            new_warps=0,events_changed=0,native=False,integrated=False)))
