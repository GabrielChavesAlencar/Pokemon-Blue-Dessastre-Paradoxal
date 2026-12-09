"""Detached Map5078 approved geometry verification."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="431ce570a2129bc2b980419af5246057e3699428ae1fcdf5677def0c0371f837"
SHOW="3018a74a4d1430387bd73421a1f0721032461c8d2e020b70f725d13c46159279"
KEY,PEER="LAVERRE_VALERIE","LAVERRE_ALA_LESTE"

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
    raw=Path(__file__).with_name("laverre-valerie-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["port"];c=g["Valerie"]
    assert g["map"]==5078 and g["guards_same"] and g["no_teleport_XY_escape_panel"] and g["insignia_and_TM99_unchanged"]
    assert g["source_size"]==[21,16] and g["preview_size"]==[35,19]
    assert [p[k] for k in ("peer","peer_event","peer_preview_art")]==[5072,3,[[21,1],[21,2]]]
    assert [c[k] for k in ("event","source","name","handler")]==[3301,[10,4],"KALOS_FAIRY_VALERIE","valerie"]
    for mode,size,count,length in (("source","source_size",125,9),("art","preview_size",323,8)):
        w,h=g[size];f=set(map(tuple,g[mode+"_floor"]));t,a=map(tuple,p[mode]);actor=tuple(c[mode]);blocked={t,actor}
        assert len(f)==len(g[mode+"_floor"])==count+2 and len(blocked)==2 and blocked<=f and a in adj(t)
        assert all(0<=x<w and 0<=y<h for x,y in f)
        assert {(x,y) for x,y in f if x in (0,w-1) or y in (0,h-1)}=={t}
        d=walk(f-blocked,a);contacts=[d[n] for n in adj(actor) if n in d]
        assert len(d)==count and len(contacts)==4 and min(contacts)==length
        assert contacts==g["metrics"][mode]["approach_steps"]
        if mode=="art":
            assert not f.intersection(map(tuple,g["blocked_look_only"]))
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_laverre_gym as gym
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,gym,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5078]["symbol"]==KEY and rows[5072]["symbol"]==PEER
    assert [rows[5078][k] for k in ("width","height","palette_role")]==[21,16,"7"]
    v=bundle.opening_layouts(laverre_gym_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==16 and all(len(r)==21 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==set(map(tuple,g["source_floor"]))
    p=g["port"];a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==p["source"] and a.get("event",1)==1
    assert [b["trigger"],b["standing"]]==p["peer_source"]
    # Match the original assembler's numbering for ports without an explicit event.
    east_ids={target:spec.get("event",i) for i,(target,spec)
              in enumerate(sorted(v[PEER]["links"].items()),1)}
    assert east_ids[KEY]==p["peer_event"]==3
    assert gym.ACTIONS[KEY]==((3301,(10,4),"KALOS_FAIRY_VALERIE","valerie"),)
    assert gym.GATES[(PEER,KEY)][0]=="arena"
    rb=(Path(gym.__file__).parent/gym.RUNTIME).read_text(encoding="utf-8")
    assert all(s in rb for s in ("SEALS.values.all?","TRAINERS.values.all?","native_win?(:BLUE_KALOS_VALERIE_LEADER",
        "BlueRegions.award","laverre_valerie_won",":DAZZLINGGLEAM","laverre_tm99_received","pbReceiveItem(:TM99)"))

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LAVERRE_VALERIE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5078,preview_sha256=SHOW,native_dims=[21,16],draft_dims=[35,19],connected=[125,323],
            steps_to_valerie=[9,8],peer=5072,event=3301,guard_and_rewards_unchanged=True,
            no_escape_teleport=True,new_warps=0,events_changed=0,native=False,integrated=False)))
