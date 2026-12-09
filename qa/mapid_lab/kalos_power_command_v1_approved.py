"""Detached Map5156 approved geometry verification, never mounts the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
FIX = "fc9ebb953b11e579564feb658944e4243f809bc49636c4e07a8923b9c75eb4ae"
SHOW = "6cd6186c232e1bf3299d67f66427e17e222e796ab35bd43992c572c75df39824"
KEY, PEER = "USINA_COMANDO", "USINA_GERADOR"
START = (12,18)
ROLES = [(2701,[9,13],"battle(:admin)"),(2702,[15,10],"battle(:aliana)"),(2703,[13,6],"restore_grid")]

def adj(p):
    x,y=p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def walk(cells,start):
    assert start in cells
    d,q={start:0},deque([start])
    while q:
        p=q.popleft()
        for n in adj(p):
            if n in cells and n not in d:
                d[n]=d[p]+1
                q.append(n)
    return d

def geometry():
    raw=Path(__file__).with_name("power-command-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw);p=g["port"]
    assert g["map"]==5156 and g["native_and_art_extent"]==[25,20] and g["no_new_activations_or_warps"]
    assert [p[k] for k in ("event","coords","peer","peer_event","peer_native","peer_approved_art")]==[
        1,[[12,19],[12,18]],5159,2,[[17,1],[17,2]],[[31,1],[31,2]]]
    assert [(a[0],a[2],a[3]) for a in g["actors"].values()]==ROLES
    f=set(map(tuple,g["floor_exact_native_and_art"]));blocked={(12,19),*(tuple(p) for _,p,_ in ROLES)}
    assert len(f)==len(g["floor_exact_native_and_art"])==143 and blocked<=f and len(blocked)==4
    assert all(0<=x<25 and 0<=y<20 for x,y in f)
    assert {p for p in f if p[0] in (0,24) or p[1] in (0,19)}=={(12,19)}
    dry=f-blocked;d=walk(dry,START)
    assert len(d)==139
    for (_,tile,_),name,steps in zip(ROLES,("A","L","C"),(7,10,12)):
        candidates=[n for n in adj(tile) if n in d]
        nearest=min(candidates,key=d.get)
        assert d[nearest]==walk(dry,nearest)[START]==steps==g["proof"]["steps_to_roles_each_direction"][name]
    return g,f

def source(root,g,f):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_power_generator as gen
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,gen,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5156]==g["source"]["item"] and rows[5159]["symbol"]==PEER
    assert KEY not in bundle.opening_layouts(power_plant_mode=True)
    v=bundle.opening_layouts(power_generator_mode=True);m=v[KEY];z=m["local_tile_slots"]
    assert set(m["links"])=={PEER} and len(z)==20 and all(len(r)==25 for r in z)
    assert {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}==f
    a,b=m["links"][PEER],v[PEER]["links"][KEY]
    assert [a["trigger"],a["standing"]]==g["port"]["coords"] and a.get("event",1)==1
    assert [b["trigger"],b["standing"]]==g["port"]["peer_native"] and b["event"]==2
    assert [(e,list(p),cb) for e,p,_,cb in gen.ACTIONS[KEY]]==ROLES
    assert all(cb!="restore_grid" for e,p,name,cb in gen.ACTIONS[PEER])
    assert gen.GATES[(PEER,KEY)][0]=="command"
    rb=(Path(gen.__file__).parent/gen.RUNTIME).read_text(encoding="utf-8")
    assert all(g["source"][k].strip() in rb for k in ("gate","flows"))

if __name__=="__main__":
    g,f=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g,f)
        print("KALOS_POWER_COMMAND_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5156,preview_sha256=SHOW,dims=[25,20],floor=143,connected=139,steps=[7,10,12],
           peer=5159,roles=[2701,2702,2703],console_unchanged=True,new_warps=0,native=False,integrated=False)))
