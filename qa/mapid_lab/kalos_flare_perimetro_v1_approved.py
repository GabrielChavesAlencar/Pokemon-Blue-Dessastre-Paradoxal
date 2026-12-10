"""Validate the approved Kalos Flare perimeter projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="73a4a0a0c7cef642c456241dea6ec0b0127fb8b5a3b961fbd0900fc49d0dcffe"
SHOW="db1c1412d8cea532a7fb9451fcb5158c7b9bc9a811c7a36f35e1e7370a4e9fe8"
KEY="HQ_FLARE_PERIMETRO"
PEER="HQ_FLARE_ENTRADA"
SERVICE="HQ_FLARE_SAIDA_SERVICO"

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
    raw=Path(__file__).with_name("flare-perimetro-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    assert g["identity"]["id"]==5062 and g["visual_size"]==[55,40] and g["no_new_links"]
    assert len(g["stairs"])==5
    p=g["portal"]
    assert (p["ev"],p["peer"],p["peer_e"],p["return_guarded"])==(1,5061,2,False)
    assert p["peer_V1"]==[[2,11],[3,11]]
    assert g["optional_service_not_in_visual"]["not_added_to_art"]
    for mode,w,h,idx,count,expected in (("native",25,18,1,131,[10,11,17]),("draft",55,40,2,489,[91,22,130])):
        cells=g[mode+"_cells"];f=set(map(tuple,cells))
        door,start=map(tuple,p[mode])
        actors=[tuple(v[idx]) for v in g["actors"].values()]
        blocked={door,*actors}
        assert len(f)==len(cells)==count+4 and all(0<=x<w and 0<=y<h for x,y in f)
        assert len(blocked)==4 and blocked<=f and tuple(g[mode+"_seal"]) not in f
        dry=f-blocked
        assert start in adj(door)
        d=walk(dry,start)
        assert len(d)==count
        a=[min((d[q],q) for q in adj(actor) if q in d) for actor in actors]
        assert [n for n,q in a]==expected and all(walk(dry,q)[start]==n for n,q in a)
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_flare_hq as hq
    import kalos_flare_egress as egress
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,hq,egress,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5062]==g["identity"] and rows[5061]["symbol"]==PEER
    base=bundle.opening_layouts(flare_hq_mode=True)
    later=bundle.opening_layouts(flare_egress_mode=True)
    m=base[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==18 and all(len(r)==25 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,s in enumerate(r) if s==terrain.INDOOR["floor"]}==set(map(tuple,g["native_cells"]))
    assert z[3][12]!=terrain.INDOOR["floor"]
    def contact(profile,here,there,pair,e):
        ports=profile[here]["links"]
        assert [ports[there]["trigger"],ports[there]["standing"]]==pair and number(ports,there)==e
    p=g["portal"]
    for v in (base,later):
        contact(v,KEY,PEER,p["native"],1)
        contact(v,PEER,KEY,p["peer_native"],2)
    assert SERVICE not in base and set(later[KEY]["links"])=={PEER,SERVICE}
    svc=g["optional_service_not_in_visual"]
    assert rows[svc["peer"]]["symbol"]==SERVICE
    contact(later,KEY,SERVICE,svc["native"],2)
    contact(later,SERVICE,KEY,svc["peer_native"],1)
    assert egress.ACTIONS[KEY][0][:2]==(4401,tuple(svc["event4401"]))
    assert hq.GATES[(PEER,KEY)][0]=="inner" and (KEY,PEER) not in hq.GATES
    assert [[n,list(xy),name,cb] for n,xy,name,cb in hq.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FLARE_PERIMETRO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5062,preview_sha256=SHOW,native_dims=[25,18],draft_dims=[55,40],connected=[131,489],actors=3,
            return_map=5061,deep_seal_closed=True,service_only_in_later_profile=True,new_warps=0,native=False,integrated=False)))
