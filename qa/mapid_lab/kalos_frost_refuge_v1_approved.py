"""Detached verification of Map5054 and the existing rescue sequence."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="e24fc78711d897bfac50ed2159471c28d1e80b2cba39c63847fb35b6dbfda5bd"
SHOW="9ca412b796f5174a414b36733382932978a264148f15693cf8e15aa8fdd34416"
KEY,PEER="FROST_REFUGIO","FROST_GELO"
IDS=[3801,3802,3803,3804]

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

def geometry():
    raw=Path(__file__).with_name("frost-refuge-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["ports"];ns=g["actors"]
    assert g["source"]["id"]==5054 and g["source"]["width"]==25 and g["source"]["height"]==17
    assert g["scale"]["art_tiles"]==[29,26] and g["no_game_source_writes"] and g["no_new_exits_mechanics_or_rewards"]
    assert p["peer_id"]==5053 and p["peer_approved_V2_art"]==[[38,2],[38,3]]
    assert p["native"]==[[12,16],[12,15]] and p["V1"]==[[12,25],[12,24]]
    assert [o[0] for o in ns.values()]==IDS
    for mode,field,idx,w,h,count,metrics in (
        ("native","native_cells",1,25,17,173,"source"),
        ("V1","proposed_cells",2,29,26,262,"V1_visual"),
    ):
        f=set(map(tuple,g[field]));t,a=map(tuple,p[mode]);positions={k:tuple(o[idx]) for k,o in ns.items()}
        blocked={t,*positions.values()}
        assert len(f)==len(g[field])==count+5 and len(blocked)==5 and blocked<=f
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={t}
        dry=f-blocked;d=walk(dry,a)
        assert len(d)==count and set(adj(t))&dry=={a}
        ends={k:min((n for n in adj(o) if n in d),key=d.get) for k,o in positions.items()}
        assert {k:d[n] for k,n in ends.items()}==g["metrics"][metrics]["steps_from_arrival_to_actor"]
        assert all(walk(dry,n)[a]==d[n] for n in ends.values())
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
    assert reg["source"]==PIN and rows[5054]==g["source"] and rows[5053]["symbol"]==PEER
    v=bundle.opening_layouts(frost_cavern_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==17 and all(len(r)==25 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["native_cells"]))
    p=g["ports"];a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["native"] and [b["trigger"],b["standing"]]==p["peer_native"]
    assert [[n,list(xy),name,cb] for n,xy,name,cb in frost.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    rb=(Path(frost.__file__).parent/frost.RUNTIME).read_text(encoding="utf-8")
    assert all(x in rb for x in ("guards_clear?(local) && won?(local, :mable)",
        "key == :mable && !guards_clear?(local)","BlueKalosDendemille.open?",
        'return false if local["kalos_frost_abomasite_received"] == true',
        "GameData::Item.try_get(:ABOMASITE) && pbReceiveItem(:ABOMASITE)"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_FROST_REFUGE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5054,preview_sha256=SHOW,native_dims=[25,17],draft_dims=[29,26],connected=[173,262],
            draft_approaches=[15,16,14,20],peer=5053,actors=IDS,guard_and_reward_unchanged=True,
            new_warps=0,events_changed=0,native=False,integrated=False)))
