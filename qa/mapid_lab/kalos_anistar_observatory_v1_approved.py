"""Detached verification of Map5013 and its directional portal guards."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="90a665c13aa738b4a1714e43c6a1d40cee570bf4c2fc5d20e3ac506c430b0e59"
SHOW="65e3166b2bc35316e728bd812717ee8252b573770eb98669d3a1ad8dd2855aed"
KEY="ANISTAR_GINASIO"
PEERS={"E":"ANISTAR","A":"ANISTAR_OLYMPIA"}
IDS=list(range(4001,4007))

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

def numbered(spec):
    return {t:o.get("event",i) for i,(t,o) in enumerate(sorted(spec.items()),1)}

def geometry():
    raw=Path(__file__).with_name("anistar-observatory-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["ports"];ns=g["actors"]
    assert g["native_map"]["id"]==5013 and g["draft_dimensions"]==[39,30]
    assert g["perspective_only"] and g["gates_unchanged"] and g["decorative_rings_no_new_warp"]
    assert [(o["e"],o["peer"],o["peer_event"]) for o in p.values()]==[(1,5012,2),(2,5014,1)]
    assert p["E"]["peer_approved"]==[[60,25],[60,26]] and [o[0] for o in ns.values()]==IDS
    for mode,field,tag,idx,w,h,count,length in (
        ("native","source_floor","native",1,27,19,197,16),
        ("draft","draft_floor","proposal",2,39,30,420,27),
    ):
        f=set(map(tuple,g[field]));(at,a),(bt,b)=[tuple(map(tuple,p[k][mode])) for k in PEERS]
        actors={k:tuple(o[idx]) for k,o in ns.items()};blocked={at,bt,*actors.values()}
        assert len(f)==len(g[field])==count+8 and len(blocked)==8 and blocked<=f
        assert all(0<=x<w and 0<=y<h for x,y in f) and a in adj(at) and b in adj(bt)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={at}
        u,v=walk(f-blocked,a),walk(f-blocked,b)
        assert len(u)==len(v)==count and u[b]==v[a]==length
        assert {k:min(u[q] for q in adj(o) if q in u) for k,o in actors.items()}==g["bfs"][tag]["steps_from_city_to_event"]
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_anistar as area
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,area,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5013]==g["native_map"]
    v=bundle.opening_layouts(anistar_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==19 and all(len(r)==27 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["source_floor"]))
    for label,sym in PEERS.items():
        p=g["ports"][label];a,b=m["links"][sym],v[sym]["links"][KEY]
        assert rows[p["peer"]]["symbol"]==sym
        assert [a["trigger"],a["standing"]]==p["native"] and numbered(m["links"])[sym]==p["e"]
        assert [b["trigger"],b["standing"]]==p["peer_native"] and numbered(v[sym]["links"])[KEY]==p["peer_event"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in area.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    assert area.GATE==(KEY,PEERS["A"])
    rb=(Path(area.__file__).parent/area.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("[:star, :moon, :sun]", "TRAINERS.values.all?",
        'local["anistar_alignment_next"] = 0',"not a gate","[actor.x, actor.y] == [13, 18]"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_ANISTAR_OBSERVATORY_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5013,preview_sha256=SHOW,native_dims=[27,19],draft_dims=[39,30],connected=[197,420],
            steps=[16,27],peers=[5012,5014],actors=IDS,arena_gate_only=True,alignment=["star","moon","sun"],
            new_warps=0,events_changed=0,native=False,integrated=False)))
