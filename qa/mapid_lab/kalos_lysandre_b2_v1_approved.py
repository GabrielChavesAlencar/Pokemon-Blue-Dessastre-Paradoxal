"""Validate the approved Kalos second basement projection without mounting the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="0e8784f94093f4d221e32d944da0d9771bfe027c863b26a9ee01be75c1e4450d"
SHOW="5f0c50557d7de1b8e442667ecd57e6fb2e51572cefa62d9e28faa635c097a7f9"
KEY="LYSANDRE_B2"
PEER="LYSANDRE_B1"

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

B3="LYSANDRE_B3"

def geometry():
    raw=Path(__file__).with_name("lysandre-b2-v1-geometry.json").read_bytes()
    assert sha256(raw).hexdigest()==FIX
    g=json.loads(raw)
    assert g["identity"]["id"]==5103 and g["art_dimensions"]==[65,15] and g["source_shape_px"]==[786,182]
    assert g["reference_only_AZ_no_script"] and g["no_gameplay_writes_or_unlocked_B3"]
    a,b=g["return"],g["optional_later_profile"]
    assert (a["peer"],a["peer_e"],a["e"],a["return_requires_key"])==(5102,4,1,False)
    assert (b["peer"],b["e"],b["closed_in_wings"])==(5104,2,True)
    for mode,w,h,actor_index,count,steps,actor_steps,field in (
        ("native",25,17,1,116,16,[5,14],"source_wings_cells"),
        ("draft",65,15,2,471,62,[8,58],"draft_wings_cells"),
    ):
        f=set(map(tuple,g[field]))
        door,start=map(tuple,a[mode]); post,stand=map(tuple,b[mode])
        actors=[tuple(v[actor_index]) for v in g["actors"].values()]
        assert len(f)==len(g[field])==count+3 and all(0<=x<w and 0<=y<h for x,y in f)
        assert {door,*actors}<=f and len({door,post,*actors})==4 and post not in f
        for hq in (False,True):
            floor=f|({post} if hq else set())
            assert all(t in floor for t in (door,start,stand)) and stand in adj(post)
            dry=floor-{door,post,*actors}
            assert set(adj(door))&dry=={start}
            paths=walk(dry,start)
            assert len(paths)==count and paths[stand]==walk(dry,stand)[start]==steps
            assert [min(paths[q] for q in adj(actor) if q in paths) for actor in actors]==actor_steps
    return g

def source(root,g):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_lysandre_wings as wings
    import kalos_flare_hq as hq
    import kalos_opening_terrain as terrain
    assert all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,wings,hq,terrain))
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    assert reg["source"]==PIN and rows[5103]==g["identity"]
    assert rows[5102]["symbol"]==PEER and rows[5104]["symbol"]==B3
    a,b=g["return"],g["optional_later_profile"]
    def floor(m):
        z=m["local_tile_slots"]
        assert len(z)==17 and all(len(r)==25 for r in z)
        return {(x,y) for y,r in enumerate(z) for x,slot in enumerate(r) if slot==terrain.INDOOR["floor"]}
    def contact(profile,here,there,pair,ev=None):
        ports=profile[here]["links"]
        assert [ports[there]["trigger"],ports[there]["standing"]]==pair
        if ev is not None:
            assert number(ports,there)==ev
    base=bundle.opening_layouts(lysandre_wings_mode=True)
    later=bundle.opening_layouts(flare_hq_mode=True)
    assert set(base[KEY]["links"])=={PEER} and B3 not in base
    assert set(later[KEY]["links"])=={PEER,B3} and set(later[B3]["links"])=={KEY}
    native=set(map(tuple,g["source_wings_cells"]))
    assert floor(base[KEY])==native and floor(later[KEY])==native|{tuple(b["native"][0])}
    for profile in (base,later):
        contact(profile,KEY,PEER,a["native"],1)
        contact(profile,PEER,KEY,a["peer_native"],4)
    contact(later,KEY,B3,b["native"],2)
    contact(later,B3,KEY,b["peer_native"],1)
    assert (KEY,PEER) not in wings.GATES and (KEY,PEER) not in hq.GATES
    assert hq.GATES[(KEY,B3)][0]=="archive" and (B3,KEY) not in hq.GATES
    assert [[n,list(xy),name,cb] for n,xy,name,cb in wings.ACTIONS[KEY]]==[[o[0],o[1],o[3],o[4]] for o in g["actors"].values()]
    author=Path(hq.__file__).read_text(encoding="utf-8")
    assert '(4202, b"LYSANDRE_B2_SEALED_POST", "archive_post")' in author
    assert 'BlueKalosFlareHQ.{key}_open?' in author
    rb=(Path(hq.__file__).parent/hq.RUNTIME).read_text(encoding="utf-8")
    assert "!!(flags && ready? && BlueKalosLysandreWings.elevator_open?)" in rb

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_LYSANDRE_B2_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5103,preview_sha256=SHOW,native_dims=[25,17],draft_dims=[65,15],connected=[116,471],
            draft_steps_to_post=62,return_map=5102,return_needs_key=False,wings_b3_sealed=True,hq_b3_gated=True,
            new_warps=0,native=False,integrated=False)))
