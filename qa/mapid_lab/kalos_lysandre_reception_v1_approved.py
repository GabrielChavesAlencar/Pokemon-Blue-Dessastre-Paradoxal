"""Detached QA for Map5105 during the first visit only."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="809fc2fe2fe7fdf92a21cee373d139648409189eb5243e9082f8ed8c16c942f1"
SHOW="25f2c5a0a9a71411131b31cc2f501e10c676f8442a45973a7bac1fb3b4a6f027"
KEY,PEER="LYSANDRE_RECEPCAO","CAFE_LYSANDRE"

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
    return {t:o.get("event",i) for i,(t,o) in enumerate(sorted(links.items()),1)}[key]

def geometry():
    raw=Path(__file__).with_name("lysandre-reception-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["contacts"];ns=g["actors"]
    assert g["native_identity"]["id"]==5105 and g["draft_dims"]==[19,32]
    assert g["original_no_lower_level_access"] and p["peer"]==5021 and p["peer_approved"]==[[16,4],[16,5]]
    assert p["event"]==p["peer_event"]==1 and [o[0] for o in ns.values()]==[4101,4102,4103]
    for mode,idx,w,h,count,expected in (
        ("native",1,25,19,159,[8,9,15]),("draft",2,19,32,256,[14,19,26]),
    ):
        f=set(map(tuple,g[mode+"_floor"]));t,a=map(tuple,p[mode]);actors=[tuple(o[idx]) for o in ns.values()]
        blocked={t,*actors}
        assert len(f)==len(g[mode+"_floor"])==count+4 and len(blocked)==4 and blocked<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={t}
        dry=f-blocked;d=walk(dry,a)
        assert len(d)==count and a in adj(t)
        ends=[min((v for v in adj(o) if v in d),key=d.get) for o in actors]
        assert [d[n] for n in ends]==expected and [walk(dry,n)[a] for n in ends]==expected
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
    assert reg["source"]==PIN and rows[5105]==g["native_identity"] and rows[5021]["symbol"]==PEER
    v=bundle.opening_layouts(lysandre_entry_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==19 and all(len(r)==25 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_floor"]))
    p=g["contacts"];a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["native"] and number(m["links"],PEER)==p["event"]
    assert [b["trigger"],b["standing"]]==p["peer_native"] and number(v[PEER]["links"],KEY)==p["peer_event"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in entry.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    assert entry.GATES[(PEER,KEY)][0]=="lab"
    rb=(Path(entry.__file__).parent/entry.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("BlueKalosAnistar.psychic_open?",
        'staff_clear?(local) && local["kalos_lysandre_shelf_open"] == true',
        "return false if key == :lysandre && !lab_open?",
        "BlueKalosLaverreGym.native_win?(kind, name)","A passagem inferior ainda está isolada."))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LYSANDRE_RECEPTION_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5105,preview_sha256=SHOW,native_dims=[25,19],draft_dims=[19,32],connected=[159,256],
            draft_approaches=[14,19,26],peer=5021,actors=[4101,4102,4103],lower_level_closed=True,
            new_warps=0,events_changed=0,native=False,integrated=False)))
