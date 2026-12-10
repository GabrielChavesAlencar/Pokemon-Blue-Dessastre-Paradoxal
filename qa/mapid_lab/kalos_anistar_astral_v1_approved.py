"""Detached Map5014 approval check, not a game install."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="bd5b17e4fe576c63030d9a48bbdfe7c79f2ba28ba090accc41c286c669a29e79"
SHOW="7a13e51827e869be2746894d008a8fb0563874ec21951235e0e3627b18d8d7cc"
KEY,PEER="ANISTAR_OLYMPIA","ANISTAR_GINASIO"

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
    raw=Path(__file__).with_name("anistar-astral-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["only_port"];o=g["only_actor"]
    assert g["map"]["id"]==5014 and g["draft_dims"]==[35,30] and g["disc_diameter_tiles"]==[21,21]
    assert g["styling_only_no_new_exits"] and p["peer"]==5013 and p["peer_approved_V1"]==[[19,2],[19,3]]
    assert p["event"]==1 and p["peer_event"]==2
    assert o["event"]==4001 and o["native"]==[10,4] and o["draft"]==[17,10]
    for mode,w,h,count,length in (("native",21,15,114,8),("draft",35,30,330,17)):
        field=mode+"_cells";f=set(map(tuple,g[field]));t,a=map(tuple,p[mode]);lead=tuple(o[mode]);occupied={t,lead}
        assert len(f)==len(g[field])==count+2 and len(occupied)==2 and occupied<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={t}
        dry=f-occupied;d=walk(dry,a)
        assert set(adj(t))&dry=={a} and len(d)==count
        end=min((q for q in adj(lead) if q in d),key=d.get)
        assert d[end]==walk(dry,end)[a]==length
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
    assert reg["source"]==PIN and rows[5014]==g["map"] and rows[5013]["symbol"]==PEER
    v=bundle.opening_layouts(anistar_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==15 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_cells"]))
    p=g["only_port"];a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["native"] and number(m["links"],PEER)==p["event"]
    assert [b["trigger"],b["standing"]]==p["peer_native"] and number(v[PEER]["links"],KEY)==p["peer_event"]
    assert area.ACTIONS[KEY]==((4001,(10,4),"ANISTAR_OLYMPIA","olympia"),)
    assert area.GATE==(PEER,KEY)
    rb=(Path(area.__file__).parent/area.RUNTIME).read_text(encoding="utf-8")
    assert all(s in rb for s in ('BADGE = "PSYCHIC"', "arena_open?", "TRAINERS.values.all?",
        'native_win?(:BLUE_KALOS_OLYMPIA_LEADER, "Olympia")', "BlueRegions.award(state, REGION, BADGE) == true",
        "GameData::Item.try_get(:TM04)", "item.move == :CALMMIND", "unless pbReceiveItem(:TM04)",
        'return false if local["anistar_tm04_received"] == true','local["anistar_tm04_received"] = true'))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_ANISTAR_ASTRAL_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5014,preview_sha256=SHOW,native_dims=[21,15],draft_dims=[35,30],connected=[114,330],
            approaches=[8,17],peer=5013,olympia=4001,gate_and_rewards_unchanged=True,
            new_warps=0,events_changed=0,native=False,integrated=False)))
