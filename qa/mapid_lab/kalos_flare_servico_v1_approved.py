"""Validate the approved Kalos Flare service corridor projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="2fe2fe7de5d7e10caa27e4bcffc960ede5c9a1b7ddca9762c1a1251f6bec5219"
SHOW="7093b56b8e8870ec182e70281f8aa122d523e359fa348677298c6d6455713ab1"
KEY="HQ_FLARE_SAIDA_SERVICO"
PEERS={"P":"HQ_FLARE_PERIMETRO","G":"GEOSENGE"}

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
    raw=Path(__file__).with_name("flare-servico-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    assert g["identity"]["id"]==5063 and g["same_native_and_visual_size"]==[21,15] and g["no_source_edits"]
    ports=g["native_and_visual_portals"]
    assert [(p["event"],p["peer"],p["peer_event"]) for p in ports.values()]==[(1,5062,2),(2,5055,5)]
    f=set(map(tuple,g["native_and_visual_floor"]))
    door1,start1=map(tuple,ports["P"]["tiles"]);door2,start2=map(tuple,ports["G"]["tiles"])
    actor=tuple(g["native_and_visual_actor"]["xy"])
    rects={(x,y) for x0,y0,x1,y1 in g["source_floor_rectangles"] for x in range(x0,x1+1) for y in range(y0,y1+1)}
    assert f==rects|{door1,door2} and len(f)==99 and all(0<=x<21 and 0<=y<15 for x,y in f)
    dry=f-{door1,door2,actor}
    assert len(dry)==96 and set(adj(door1))&dry=={start1} and set(adj(door2))&dry=={start2}
    r1,r2=walk(dry,start1),walk(dry,start2)
    assert len(r1)==len(r2)==96 and r1[start2]==r2[start1]==20
    assert [min(d[x] for x in adj(actor) if x in d) for d in (r1,r2)]==[7,11]
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_flare_egress as egress
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,egress,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5063]==g["identity"]
    base=bundle.opening_layouts(flare_hq_mode=True)
    v=bundle.opening_layouts(flare_egress_mode=True)
    assert KEY not in base and all(KEY not in base[peer]["links"] for peer in PEERS.values())
    m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==15 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,s in enumerate(r) if s==terrain.INDOOR["floor"]}==set(map(tuple,g["native_and_visual_floor"]))
    for k,target in PEERS.items():
        p=g["native_and_visual_portals"][k]
        assert rows[p["peer"]]["symbol"]==target
        for here,there,pair,e in ((KEY,target,p["tiles"],p["event"]),(target,KEY,p["peer_tiles"],p["peer_event"])):
            pmap=v[here]["links"]
            assert [pmap[there]["trigger"],pmap[there]["standing"]]==pair and number(pmap,there)==e
    assert set(egress.EDGES)=={(PEERS["P"],KEY),(KEY,PEERS["G"])}
    assert egress.REENTRY_GATES=={(KEY,PEERS["P"]),(PEERS["G"],KEY)}
    p=g["native_and_visual_actor"]
    assert egress.ACTIONS[KEY]==((p["e"],tuple(p["xy"]),"HQ_SERVICE_DIRECTION",p["method"]),)
    block=v[PEERS["P"]]["local_tile_slots"][3][12]
    assert block==base[PEERS["P"]]["local_tile_slots"][3][12]!=terrain.INDOOR["floor"]
    rb=(Path(egress.__file__).parent/egress.RUNTIME).read_text(encoding="utf-8")
    assert all(t in rb for t in ("def self.reentry_open?","ready?","BlueKalosFlareHQ.perimeter_clear?"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FLARE_SERVICO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5063,preview_sha256=SHOW,native_dims=[21,15],draft_dims=[21,15],connected=[96,96],steps=20,
            peers=[5062,5055],outward_unguarded=True,reentry_guarded=True,deep_seal_closed=True,new_warps=0,native=False,integrated=False)))
