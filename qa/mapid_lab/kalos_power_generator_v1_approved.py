"""Detached geometry QC. Does not mount or modify the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
FIX = "d7fc2e1a9a35e2b2277a44f636a93b085bee230aa21fdff9ddeec8534596ee8c"
SHOW = "4c8c4eee8cdcebcde86fb848b7b7788aa235259c92509656e5c8eeded31a0ea0"
KEY = "USINA_GERADOR"
PEERS = {"A": "USINA_CORREDOR", "C": "USINA_COMANDO"}

def adj(p):
    x,y = p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def walk(f, p):
    assert p in f
    d,q = {p:0},deque([p])
    while q:
        a = q.popleft()
        for b in adj(a):
            if b in f and b not in d:
                d[b] = d[a] + 1
                q.append(b)
    return d

def geometry():
    raw = Path(__file__).with_name("power-generator-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest() == FIX
    g = json.loads(raw)
    assert g["map"] == 5159 and g["native_size"] == [33,24] and g["art_size"] == [63,43]
    assert g["no_changed_power_state"] and g["reference_command_center_but_mapid_north"]
    assert [(p["event"],p["peer"],p["peer_event"]) for p in g["portals"].values()] == [(1,5157,2),(2,5156,1)]
    assert [p["draft"] for p in g["portals"].values()] == [[[31,42],[31,41]],[[31,1],[31,2]]]
    assert [v[0] for v in g["actors"].values()] == list(range(2701,2707))
    for floor, size, mode, tag, i, count, steps in (
        ("native_floor","native_size","native","native",1,337,33),
        ("art_floor","art_size","draft","proposed",2,763,83),
    ):
        w,h = g[size]
        f = set(map(tuple,g[floor]))
        (at,a),(bt,b) = [tuple(map(tuple,g["portals"][k][mode])) for k in PEERS]
        actors = {k:tuple(v[i]) for k,v in g["actors"].items()}
        blocked = {at,bt,*actors.values()}
        assert len(f) == len(g[floor]) == count + 8 and len(blocked) == 8 and blocked <= f
        assert all(0 <= x < w and 0 <= y < h for x,y in f)
        assert a in adj(at) and b in adj(bt)
        dry = f - blocked
        u,v = walk(dry,a),walk(dry,b)
        assert len(u) == len(v) == count and u[b] == v[a] == steps
        for k,p in actors.items():
            assert [min(j[n] for n in adj(p) if n in j) for j in (u,v)] == g["proof"][tag]["all_actor_approaches"][k]
        if mode == "draft":
            assert not any(26 <= x <= 35 and 13 <= y <= 19 for x,y in f)
            assert b not in walk({(x,y) for x,y in dry if not (28 <= x <= 34 and 3 <= y <= 4)},a)
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip() == PIN
    sys.path[:0] = [str(root/"qa/kalos_fossil_windows"), str(root/"scripts/regions"), str(root)]
    import kalos_opening_bundle as bundle
    import kalos_power_generator as gen
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,gen,terrain))
    reg = json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows = {m["id"]:m for m in reg["maps"]}
    assert reg["source"] == PIN and rows[5159] == g["pin"]["catalog"]
    assert KEY not in bundle.opening_layouts(power_plant_mode=True)
    layouts = bundle.opening_layouts(power_generator_mode=True)
    m = layouts[KEY]
    cells = m["local_tile_slots"]
    assert len(cells) == 24 and all(len(r) == 33 for r in cells)
    assert {(x,y) for y,row in enumerate(cells) for x,slot in enumerate(row)
            if slot == terrain.INDOOR["floor"]} == set(map(tuple,g["native_floor"]))
    assert set(m["links"]) == set(PEERS.values())
    for label,symbol in PEERS.items():
        port = g["portals"][label]
        front,back = m["links"][symbol],layouts[symbol]["links"][KEY]
        assert rows[port["peer"]]["symbol"] == symbol
        assert [front["trigger"],front["standing"]] == port["native"]
        assert [back["trigger"],back["standing"]] == port["peer_native"]
        assert front.get("event",1) == port["event"] and back.get("event",1) == port["peer_event"]
    assert [(e,list(xy),cb) for e,xy,_,cb in gen.ACTIONS[KEY]] == [
        (e,xy,"battle(:"+role+")") for e,xy,_,role in g["actors"].values()]
    assert [(e,cb) for e,_,_,cb in gen.ACTIONS["USINA_COMANDO"] if cb == "restore_grid"] == [(2703,"restore_grid")]
    assert gen.GATES[(KEY,"USINA_COMANDO")][0] == "command"
    rb = (Path(gen.__file__).parent/gen.RUNTIME).read_text(encoding="utf-8")
    assert all(g["pin"][k].strip() in rb for k in ("guards","wins","restore"))

if __name__ == "__main__":
    g=geometry()
    if sys.argv[1:] != ["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_POWER_GENERATOR_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5159, preview_sha256=SHOW, native_dims=[33,24], draft_dims=[63,43],
            connected=[337,763], steps=[33,83], peers=[5157,5156], recruits=6,
            power_restored_only_in_command=True, new_warps=0, events_changed=0, native=False, integrated=False)))
