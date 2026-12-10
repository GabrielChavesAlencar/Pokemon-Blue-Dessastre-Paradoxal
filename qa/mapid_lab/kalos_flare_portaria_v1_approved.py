"""Validate the approved Kalos Flare reception projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="0d9fc1a0d910e48c6c17636d275159c7b5aa2a62b9fea40199add0f49c6b2f10"
SHOW="2363cd2f59ac689ccaca426573e203189dd4a2df07dab6e135ff9f68fe31e19e"
KEY="HQ_FLARE_ENTRADA"
PEERS={"G":"GEOSENGE","P":"HQ_FLARE_PERIMETRO"}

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
    raw=Path(__file__).with_name("flare-portaria-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    assert g["identity"]["id"]==5061 and g["art_dimensions"]==[31,40] and g["source_ref_crop"]==[22,15,449,568]
    assert g["only_visual_left_aperture"] and g["window_nontraversable"] and g["no_elevator_or_legendary_room"]
    assert [(p["e"],p["peer"],p["peer_e"]) for p in g["portals"].values()]==[(1,5055,4),(2,5062,1)]
    for mode,field,w,h,idx,count,steps,proof in (
        ("native","native_cells",27,20,1,170,16,"native"),
        ("draft","visual_cells",31,40,2,580,39,"projected"),
    ):
        floors=set(map(tuple,g[field]))
        assert len(floors)==len(g[field])==count+4 and all(0<=x<w and 0<=y<h for x,y in floors)
        ports=[tuple(map(tuple,p[mode])) for p in g["portals"].values()]
        actors={k:tuple(v[idx]) for k,v in g["actors"].items()}
        blocked={*(a for a,b in ports),*actors.values()}
        assert len(blocked)==4 and blocked<=floors
        dry=floors-blocked
        routes=[walk(dry,b) for a,b in ports]
        assert all(b in adj(a) for a,b in ports) and all(len(d)==count for d in routes)
        assert routes[0][ports[1][1]]==routes[1][ports[0][1]]==steps
        assert {k:[min(d[q] for q in adj(a) if q in d) for d in routes] for k,a in actors.items()}==g["proof"][proof]["actor_steps_from_each"]
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_flare_hq as hq
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,hq,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5061]==g["identity"]
    assert KEY not in bundle.opening_layouts(lysandre_wings_mode=True)
    v=bundle.opening_layouts(flare_hq_mode=True)
    m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==20 and all(len(r)==27 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,s in enumerate(r) if s==terrain.INDOOR["floor"]}==set(map(tuple,g["native_cells"]))
    for k,target in PEERS.items():
        p=g["portals"][k]
        assert rows[p["peer"]]["symbol"]==target
        for here,there,pair,event in ((KEY,target,p["native"],p["e"]),(target,KEY,p["peer_native"],p["peer_e"])):
            ports=v[here]["links"]
            assert [ports[there]["trigger"],ports[there]["standing"]]==pair and number(ports,there)==event
    assert hq.GATES[(PEERS["G"],KEY)][0]=="hq" and hq.GATES[(KEY,PEERS["P"])][0]=="inner"
    assert (KEY,PEERS["G"]) not in hq.GATES and (PEERS["P"],KEY) not in hq.GATES
    assert [[n,list(xy),name,cb] for n,xy,name,cb in hq.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    rb=(Path(hq.__file__).parent/hq.RUNTIME).read_text(encoding="utf-8")
    assert all(t in rb for t in ('won?(local, :sentry)','won?(local, :lysandre)','won?(local, :xerosic)','local["kalos_hq_dossier_read"] == true','archive_open?'))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FLARE_PORTARIA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5061,preview_sha256=SHOW,native_dims=[27,20],draft_dims=[31,40],connected=[170,580],steps=[16,39],
            peers=[5055,5062],gates_unchanged=True,new_warps=0,native=False,integrated=False)))
