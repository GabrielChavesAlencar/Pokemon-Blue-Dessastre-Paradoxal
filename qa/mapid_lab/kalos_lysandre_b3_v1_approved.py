"""Validate the approved Kalos third basement projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="6ee367aece39f52b0c1292debed04bca4a29a8581348dd29bbfaacee266f60fb"
SHOW="02cb4e8a9e71eb70c702d7b9b2851515c6c50ba1873756dc27b2e9aca743e4fc"
KEY="LYSANDRE_B3"
PEER="LYSANDRE_B2"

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
    raw=Path(__file__).with_name("lysandre-b3-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    assert g["identity"]["id"]==5104 and g["visual_tiles"]==[22,47] and g["source_shape_px"]==[282,598]
    assert g["visual_consoles_scenic"] and len(g["amber_modules"])==5 and len(g["visual_steps"])==2
    assert not g["direct_geosenge_transfer"] and g["no_game_events_or_source_changes"]
    a,=g["ports"]
    assert (a["peer"],a["peer_e"],a["e"],a["return_guarded"])==(5103,2,1,False)
    assert a["peer_draft"]==[[5,3],[5,4]]
    for mode,w,h,idx,count,steps in (("native",25,18,1,155,[6,13]),("draft",22,47,2,560,[38,43])):
        f=set(map(tuple,g[mode+"_cells"]))
        door,start=map(tuple,a[mode])
        actors=[tuple(o[idx]) for o in g["actors"].values()]
        assert len(f)==len(g[mode+"_cells"])==count+3 and all(0<=x<w and 0<=y<h for x,y in f)
        blocked={door,*actors}
        assert len(blocked)==3 and blocked<=f
        dry=f-blocked
        assert set(adj(door))&dry=={start}
        d=walk(dry,start)
        assert len(d)==count
        approach=[min((d[q],q) for q in adj(actor) if q in d) for actor in actors]
        assert [n for n,q in approach]==steps and all(walk(dry,q)[start]==n for n,q in approach)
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
    assert reg["source"]==PIN and rows[5104]==g["identity"] and rows[5103]["symbol"]==PEER
    earlier=bundle.opening_layouts(lysandre_wings_mode=True)
    later=bundle.opening_layouts(flare_hq_mode=True)
    assert KEY not in earlier and KEY not in earlier[PEER]["links"]
    a,=g["ports"]
    m=later[KEY];z=m["local_tile_slots"]
    assert len(z)==18 and all(len(r)==25 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,s in enumerate(r) if s==terrain.INDOOR["floor"]}==set(map(tuple,g["native_cells"]))
    assert set(m["links"])=={PEER}
    for here,there,pair,event in ((KEY,PEER,a["native"],1),(PEER,KEY,a["peer_native"],2)):
        ports=later[here]["links"]
        assert [ports[there]["trigger"],ports[there]["standing"]]==pair and number(ports,there)==event
    assert hq.GATES[(PEER,KEY)][0]=="archive" and (KEY,PEER) not in hq.GATES
    assert [[n,list(xy),name,cb] for n,xy,name,cb in hq.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    rb=(Path(hq.__file__).parent/hq.RUNTIME).read_text(encoding="utf-8")
    dossier=rb.split("def self.dossier",1)[1].split("def self.town_scout",1)[0]
    guard=dossier.index("unless won?(local, :xerosic)")
    write=dossier.index('local["kalos_hq_dossier_read"] = true')
    assert guard<write and "return false" in dossier[guard:write] and "archive_open?" in dossier
    assert not any(v in dossier for v in ("reserve_transfer","pbTransfer","$game_temp"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LYSANDRE_B3_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5104,preview_sha256=SHOW,native_dims=[25,18],draft_dims=[22,47],connected=[155,560],
            draft_reaches=[38,43],return_map=5103,dossier_after_xerosic=True,new_warps=0,native=False,integrated=False)))
