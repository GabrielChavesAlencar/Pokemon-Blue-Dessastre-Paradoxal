"""Author the Kanto-style outer and inner Pinwheel on reference ID 4044, source only."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from source_inventory import loads, opening, require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders
from un04_nacrene_castelia_preflight import prove as registry
from un04_nacrene_kanto_outside import WEST_RESERVED, draw as nacrene, probe as nacrene_proof
from un04_route3_kanto_source import data_patch

W,H=48,38
E=(47,29)
E_IN=(46,29)
OUTER_STOP=(29,29)
GATE=(22,20)
FINAL=(9,7)
SKYARROW_RESERVED=(20,0)
CITY_IN=(1,17)
GRUNTS=[(23,17),(15,12),(18,8),FINAL]

def drawing(opened):
    s=opening.layout("Pinwheel Kanto | rascunho autoral",W,H,GRASS,exterior=True)
    fill(s,0,19,28,47,30,PATH)
    fill(s,0,20,18,24,29,PATH)
    fill(s,0,8,7,23,9,PATH)
    fill(s,0,19,4,22,18,PATH)
    fill(s,0,13,12,26,14,PATH)
    fill(s,0,30,7,41,15,WATER)
    fill(s,1,1,20,W-2,20,TREE)
    if opened:
        at(s,1,*GATE,0)
    fill(s,1,2,24,9,28,TREE)
    fill(s,1,11,25,15,30,TREE)
    fill(s,1,29,31,36,34,TREE)
    fill(s,1,3,10,8,17,TREE)
    fill(s,1,35,4,42,6,TREE)
    fill(s,1,28,15,32,17,FENCE)
    for x,y,t in ((18,27,ROCK),(15,16,ROCK),(11,9,LAMP),(12,32,FLOWERS),(32,27,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*E,0)
    s["access"]=[E]
    s["landmarks"]=[E_IN,OUTER_STOP]+(GRUNTS if opened else [])
    return validate_scene(s)

def probe(archive, *, detached=None):
    res=registry()["reserved_read_only"]
    require([res[k] for k in ("nacrene","pinwheel","skyarrow")]==[4035,4044,4065],"unexpected existing reservations")
    require(nacrene_proof(archive)["pinwheel_open"] is False,"Pinwheel already open in Nacrene")
    source,palette=source_cases(archive)
    art=source["tiles"]
    tiles=[None,palette]
    ids={0:0,GRASS:art["grass"]["tile"],PATH:art["path"]["tile"],WATER:art["water_barrier"]["tile"],
         TREE:art["tree_barrier"]["tile"],FENCE:art["fence_barrier"]["tile"],ROCK:art["rock_barrier"]["tile"],
         LAMP:art["trim_passable"]["tile"],FLOWERS:art["flower_passable"]["tile"]}
    def compile_map(scene):
        w,h=scene["width"],scene["height"]
        return build_rxdata({**scene,"tileset_id":1,"layers":[
          *[[ids[v] for v in row] for row in scene["layers"][:2]],[0]*(w*h)]},b"")
    states={}
    raws={}
    for opened in (False,True):
        scene=drawing(opened)
        raw=compile_map(scene)
        obj=loads(raw)
        require(all(native_walkable(obj,tiles,(x,y))==walkable(scene,x,y) for y in range(H) for x in range(W)),
                "Pinwheel mask changed under Kanto palette")
        require(borders(obj,tiles)=={E} and not native_walkable(obj,tiles,SKYARROW_RESERVED) and
                not obj.attrs["@events"],"unexpected bridge/edge/event")
        states[opened]=obj
        raws[opened]=raw
    paths={}
    for key,start,finish,opened in (
        ("outer",E_IN,OUTER_STOP,False),("first_grunt",E_IN,GRUNTS[0],True),
        ("second_grunt",GRUNTS[0],GRUNTS[1],True),("third_grunt",GRUNTS[1],GRUNTS[2],True),
        ("final_grunt",GRUNTS[2],FINAL,True),("final_return",FINAL,E_IN,True),
    ):
        dist=tile_path(states[opened],tiles,start,finish)
        require(dist and dist==tile_path(states[opened],tiles,finish,start),"not reversible: "+key)
        paths[key]=dist
    require(tile_path(states[False],tiles,E_IN,FINAL)is None and not native_walkable(states[False],tiles,GATE),
            "inner pursuit area accessible before the gate")
    changes=[(x,y) for y in range(H) for x in range(W) if native_walkable(states[False],tiles,(x,y))!=
             native_walkable(states[True],tiles,(x,y))]
    require(changes==[GATE],"more than one collision change")
    n=nacrene()
    before=loads(compile_map(n))
    patched=deepcopy(before)
    data_patch(patched,WEST_RESERVED,ids[PATH],0,width=n["width"],height=n["height"])
    require(not native_walkable(before,tiles,WEST_RESERVED) and tile_path(patched,tiles,CITY_IN,WEST_RESERVED)==1 and
            tile_path(states[False],tiles,E_IN,E)==1,"Nacrene return seam loops or was already active")
    if detached is not None:
        detached.update(pinwheel_closed=raws[False],pinwheel_opened=raws[True])
    return {"dimensions":[W,H],"cells_checked":2*W*H,"outer_reachable_before_pursuit":True,"inner_gate_proposal":GATE,
            "one_collision_change":changes,"reversible_walks":paths,"skyarrow_open":False,"existing_nacrene_west_closed":True,
            "events":0,"map_mounts":0,"new_ids":0,"native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_PINWHEEL_KANTO_OUTER_INNER_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
