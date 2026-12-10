"""Detached approval check for Map5021, not an install."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="f2dc3be28468faeb8182a0f7a16c4a44aa991c50fb44a6db46d12f3fb0907087"
SHOW="95b0f0e33fc9b7ace8cef326b6879ad7f98223e3476cf0cee4fe3b67da3ea7be"
KEY="CAFE_LYSANDRE"
PEERS={"E":"LUMIOSE_SUL","R":"LYSANDRE_RECEPCAO"}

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
    raw=Path(__file__).with_name("lysandre-cafe-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["ports"];ns=g["actors"]
    assert g["identity"]["id"]==5021 and g["visual_dimensions"]==[30,23]
    assert g["no_runtime_changes"] and g["no_new_mechanics"]
    assert [(o["event"],o["peer"],o["peer_event"]) for o in p.values()]==[(2,5099,5),(1,5105,1)]
    assert [o[0] for o in ns.values()]==[4101,4102,4103] and p["E"]["peer_approved_art"] is None
    for mode,field,tag,idx,w,h,count,length in (
        ("native","source_floor","source",1,21,17,118,11),
        ("draft","draft_floor","draft",2,30,23,335,18),
    ):
        f=set(map(tuple,g[field]));(at,a),(bt,b)=[tuple(map(tuple,p[k][mode])) for k in PEERS]
        actors={k:tuple(o[idx]) for k,o in ns.items()};blocked={at,bt,*actors.values()}
        assert len(f)==len(g[field])==count+5 and len(blocked)==5 and blocked<=f
        assert all(0<=x<w and 0<=y<h for x,y in f) and a in adj(at) and b in adj(bt)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={at}
        u,v=walk(f-blocked,a),walk(f-blocked,b)
        assert len(u)==len(v)==count and u[b]==v[a]==length
        assert {k:min(u[q] for q in adj(o) if q in u) for k,o in actors.items()}==g["qa"][tag]["reaches_actors"]
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_lysandre_entry as entry
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,entry,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5021]==g["identity"]
    v=bundle.opening_layouts(lysandre_entry_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])==set(PEERS.values()) and len(z)==17 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["source_floor"]))
    for label,sym in PEERS.items():
        p=g["ports"][label];a,b=m["links"][sym],v[sym]["links"][KEY]
        assert rows[p["peer"]]["symbol"]==sym
        assert [a["trigger"],a["standing"]]==p["native"] and number(m["links"],sym)==p["event"]
        assert [b["trigger"],b["standing"]]==p["peer_native"] and number(v[sym]["links"],KEY)==p["peer_event"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in entry.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    assert entry.GATES[(PEERS["E"],KEY)][0]=="cafe" and entry.GATES[(KEY,PEERS["R"])][0]=="lab"
    rb=(Path(entry.__file__).parent/entry.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("BlueKalosAnistar.psychic_open?","STAFF = [:server, :barista]",
        'staff_clear?(local) && local["kalos_lysandre_shelf_open"] == true',
        'pbConfirmMessage(_INTL("A estante esconde um trinco. Abrir?"))',
        'local["kalos_lysandre_shelf_open"] = true'))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LYSANDRE_CAFE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5021,preview_sha256=SHOW,native_dims=[21,17],draft_dims=[30,23],connected=[118,335],
            steps=[11,18],peers=[5099,5105],actors=[4101,4102,4103],latch_guard_unchanged=True,
            facade_visual_unverified=True,new_warps=0,events_changed=0,native=False,integrated=False)))
