"""Validate the approved Kalos Snowbelle gym projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="f39bdb7bdb84b3bb3152eeb725bd143d6d91d9ebc0031ed0fcd81d8865e171c1"
SHOW="1ea33db3f1f86f2585dcc86ba77b03468382e50911bab8f32d709513589e40bf"
KEY="SNOWBELLE_GINASIO"
PEERS={"C":"SNOWBELLE","O":"SNOWBELLE_ALA_OESTE","L":"SNOWBELLE_ALA_LESTE","A":"SNOWBELLE_WULFRIC"}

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
    raw=Path(__file__).with_name("snowbelle-ginasio-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    assert g["identity"]["id"]==5145 and g["proposed_size"]==[31,78] and not g["new_puzzle_or_gameplay"]
    assert len(g["original_color_bands_context_only"])==4
    assert [(p["e"],p["peer"],p["peer_e"]) for p in g["ports"].values()]==[(1,5142,4),(2,5144,1),(3,5143,1),(4,5146,1)]
    for mode,field,w,h,count,steps,guide in (
        ("native","native_walkable",27,20,169,[18,18,15],3),
        ("draft","proposed_walkable",31,78,665,[36,36,69],4),
    ):
        floor=set(map(tuple,g[field]))
        pairs=[tuple(map(tuple,p[mode])) for p in g["ports"].values()]
        actor=tuple(g["actor"][mode])
        occupied={*(a for a,b in pairs),actor}
        assert len(floor)==len(g[field])==count+5 and all(0<=x<w and 0<=y<h for x,y in floor)
        assert len(occupied)==5 and occupied<=floor
        dry=floor-occupied
        assert all(b in adj(a) for a,b in pairs)
        paths=[walk(dry,b) for a,b in pairs]
        assert all(len(d)==count for d in paths)
        assert [paths[0][b] for a,b in pairs[1:]]==steps
        assert [d[pairs[0][1]] for d in paths[1:]]==steps
        assert min(paths[0][a] for a in adj(actor) if a in paths[0])==guide
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_snowbelle_gym as gym
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,gym,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5145]==g["identity"]
    v=bundle.opening_layouts(snowbelle_gym_mode=True)
    m=v[KEY];z=m["local_tile_slots"]
    assert len(z)==20 and all(len(r)==27 for r in z) and set(m["links"])==set(PEERS.values())
    assert {(x,y) for y,r in enumerate(z) for x,s in enumerate(r) if s==terrain.INDOOR["floor"]}==set(map(tuple,g["native_walkable"]))
    for l,target in PEERS.items():
        p=g["ports"][l]
        assert rows[p["peer"]]["symbol"]==target
        for here,there,pair,e in ((KEY,target,p["native"],p["e"]),(target,KEY,p["peer_native"],p["peer_e"])):
            ports=v[here]["links"]
            assert [ports[there]["trigger"],ports[there]["standing"]]==pair and number(ports,there)==e
    assert {k:v[0] for k,v in gym.GATES.items()}=={(PEERS["C"],KEY):"gym",(KEY,PEERS["A"]):"arena"}
    a=g["actor"]
    assert gym.ACTIONS[KEY]==((a["e"],tuple(a["native"]),a["name"],"guide"),)
    rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
    assert all(s in rb for s in ("BlueKalosPokemonVillage.wulfric_met?","prior_badges?","anistar_olympia_won","orientation(local, side) == target && guards.all?"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_SNOWBELLE_GINASIO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5145,preview_sha256=SHOW,native_dims=[27,20],draft_dims=[31,78],connected=[169,665],dry_paths=[36,36,69],
            peers=[5142,5144,5143,5146],arena_guard_unchanged=True,new_warps=0,native=False,integrated=False)))
