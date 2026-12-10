"""Detached reconstruction of the Frost gallery's motion graph in both layouts."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="6c6ae81b092c2671d0d03685bbbb3b0005cdba22be8f184429b5569fca5d7930"
SHOW="9f1104177891a54ae37b1e94eaa24af1a0f4deee9b98a6f972aaf56ee54da760"
KEY="FROST_GELO"
PEERS={"E":"FROST_ENTRADA","R":"FROST_REFUGIO"}
DIR=((-1,0),(1,0),(0,-1),(0,1))

def step(p,d):
    return (p[0]+d[0],p[1]+d[1])

def distance(g,a,b,skip=()):
    q=deque([a]); seen={a:0}
    while q:
        p=q.popleft()
        for o,w in g[p]:
            if o not in seen and (p,o) not in skip:
                seen[o]=seen[p]+w
                q.append(o)
    return seen.get(b)

def validate(g,dry,ice,mode,count,length):
    ports=g["authored_ports"];actors=g["authored_actors"]
    if mode=="art":
        pairs=[p["V2_proposal"] for p in ports.values()]
        occupied=[o["V2_proposal"] for o in actors.values()]
    else:
        pairs=[p["native_ports"]["source"] for p in ports.values()]
        occupied=[o["native_event"][1] for o in actors.values()]
    e,r=[tuple(p[1]) for p in pairs];triggers={tuple(p[0]) for p in pairs};occ=set(map(tuple,occupied))
    assert not dry&ice and len(ice)==count and len(occ|triggers)==4 and (occ|triggers)<dry
    safe=dry-occ-triggers
    for t,a in pairs:
        adjacent={step(t,d) for d in DIR}&safe
        if mode=="art":
            assert adjacent=={tuple(a)}
        else:
            # The authored refuge threshold touches neighboring dry cells.
            assert tuple(a) in adjacent
    graph={p:[] for p in safe}; observed={}
    for p in safe:
        for h in DIR:
            q=step(p,h); n=0
            while q in ice:
                q=step(q,h);n+=1
            if n:
                assert q in safe
                observed[p,q]=n
            if q in safe:
                graph[p].append((q,n+1))
    strips=g["sliding_contraction"];assert set(strips)==set("12345")
    wanted={}
    for k,o in strips.items():
        a,b=map(tuple,o[mode][:2])
        assert a!=b and (a[0]==b[0] or a[1]==b[1])
        n=abs(a[0]-b[0])+abs(a[1]-b[1])-1
        assert n==g["metrics"]["ice_strip_"+("native" if mode=="native" else "proposed")][k]
        wanted[a,b]=wanted[b,a]=n
        for start,end in ((e,r),(r,e)):
            assert (distance(graph,start,end,((a,b),(b,a))) is not None)==(k=="5")
    assert len(observed)==10 and observed==wanted
    assert distance(graph,e,r)==distance(graph,r,e)==length
    for o in occ:
        for a in (e,r):
            assert any(q in safe and distance(graph,a,q) is not None for q in (step(o,d) for d in DIR))

def geometry():
    raw=Path(__file__).with_name("frost-gallery-v2-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    assert g["map_id"]==5053 and g["preserve_native_ice_tag"]==12 and g["no_new_port_gate_mechanic"]
    assert g["metrics"]["native_tiles"]==[29,22] and g["metrics"]["draft_tiles"]==[43,25]
    assert [p["native_ports"]["peer"] for p in g["authored_ports"].values()]==[5052,5054]
    assert [a["native_event"][0] for a in g["authored_actors"].values()]==[3801,3802]
    d,i,b=(set(map(tuple,g[field])) for field in ("art_dry_positions","art_ice_positions","art_scenic_nonsliding_blue"))
    assert all(0<=x<43 and 0<=y<25 for x,y in d|i|b) and not b&(d|i) and len(d)==155
    assert {(x,y) for x,y in d|i if x in (0,42) or y in (0,24)}=={(7,24)}
    validate(g,d,i,"art",44,51)
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_frost_cavern as frost
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,frost,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5053]["symbol"]==KEY
    assert [rows[5053][k] for k in ("width","height")]==[29,22]
    v=bundle.opening_layouts(frost_cavern_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==22 and all(len(r)==29 for r in z)
    for label,sym in PEERS.items():
        p=g["authored_ports"][label]["native_ports"];a,b=m["links"][sym],v[sym]["links"][KEY]
        assert rows[p["peer"]]["symbol"]==sym
        assert [a["trigger"],a["standing"]]==p["source"] and [b["trigger"],b["standing"]]==p["peer_native"]
        if "peer_event" in p:
            assert {t:o.get("event",n) for n,(t,o) in enumerate(sorted(v[sym]["links"].items()),1)}[KEY]==p["peer_event"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in frost.ACTIONS[KEY]]==[o["native_event"] for o in g["authored_actors"].values()]
    i=frost.ICE_CELLS
    assert i==set(map(tuple,g["native_ice_positions"]))
    f={(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]};assert i<f
    validate(g,f-i,i,"native",29,34)
    src=Path(frost.__file__).read_text(encoding="utf-8")
    assert '"terrain_tag": 12, "native_slide": True' in src and "BlueKalosFrostCavern.open?" in src

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FROST_GALLERY_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5053,preview_sha256=SHOW,native_dims=[29,22],draft_dims=[43,25],ice=[29,44],
            directed_slides=10,travel_both_ways=[34,51],required_strips=4,optional_tm79_no_bypass=True,
            peers=[5052,5054],actors=[3801,3802],new_warps=0,native=False,integrated=False)))
