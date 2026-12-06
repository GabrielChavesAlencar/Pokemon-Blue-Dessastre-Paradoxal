"""Source-only Castelia layout: eastern approach, functional storefronts, and Prime Pier."""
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
from un04_route3_kanto_source import data_patch
from un04_skyarrow_kanto_layout import (EAST_IN as BRIDGE_IN,EAST_RESERVED as BRIDGE_END,
                                       draw as draw_bridge,proof as bridge_proof)

W,H=48,38
E=(47,10)
ARRIVAL=(46,10)
GYM_FRONT=(10,16)
HIDEOUT_FRONT=(17,16)
PRIME_PIER=(31,32)

def draw():
    s=opening.layout("Castelia | rascunho autoral Kanto",W,H,GRASS,exterior=True)
    fill(s,0,6,9,47,11,PATH)
    fill(s,0,6,10,9,27,PATH)
    fill(s,0,6,26,44,28,PATH)
    fill(s,0,10,15,18,17,PATH)
    fill(s,0,6,15,18,17,PATH)
    fill(s,0,0,29,47,37,WATER)
    fill(s,0,29,26,33,34,PATH)
    fill(s,1,9,12,12,14,ROCK)
    fill(s,1,15,12,19,14,ROCK)
    fill(s,1,22,12,28,19,ROCK)
    fill(s,1,35,13,42,18,ROCK)
    fill(s,1,12,22,17,24,TREE)
    fill(s,1,21,23,26,24,TREE)
    fill(s,1,29,30,29,34,FENCE)
    fill(s,1,33,30,33,34,FENCE)
    for x,y,t in ((28,28,LAMP),(34,28,LAMP),(22,8,FLOWERS),(14,7,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*E,0)
    s["access"]=[E]
    s["landmarks"]=[ARRIVAL,GYM_FRONT,HIDEOUT_FRONT,PRIME_PIER]
    return validate_scene(s)

def probe(archive):
    claim=registry()["reserved_read_only"]
    require([claim[k] for k in ("skyarrow","castelia","gym3")]==[4065,4010,4011],"wrong current Castelia reference")
    require(bridge_proof(archive)["castelia_open"] is False,"bridge already opens in source")
    donor,palette=source_cases(archive)
    color=donor["tiles"]
    tiles=[None,palette]
    tokens={0:0,GRASS:color["grass"]["tile"],PATH:color["path"]["tile"],WATER:color["water_barrier"]["tile"],
            TREE:color["tree_barrier"]["tile"],FENCE:color["fence_barrier"]["tile"],ROCK:color["rock_barrier"]["tile"],
            LAMP:color["trim_passable"]["tile"],FLOWERS:color["flower_passable"]["tile"]}
    def compile_scene(s):
        w,h=s["width"],s["height"]
        return loads(build_rxdata({**s,"tileset_id":1,"layers":[
          *[[tokens[i] for i in row] for row in s["layers"][:2]],[0]*(w*h)]},b""))
    scene=draw()
    world=compile_scene(scene)
    require(not world.attrs["@events"] and not world.attrs["@encounter_list"] and borders(world,tiles)=={E},
            "an unproved city exit or story event was enabled")
    require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for x in range(W) for y in range(H)),
            "city collision differs from authored approach")
    plan=draw_bridge()
    approach=compile_scene(plan)
    require(not native_walkable(approach,tiles,BRIDGE_END),"existing bridge side already active")
    data_patch(approach,BRIDGE_END,tokens[PATH],0,width=plan["width"],height=plan["height"])
    require(tile_path(approach,tiles,BRIDGE_IN,BRIDGE_END)==1,"bridge needs a separate safe landing")
    require(tile_path(world,tiles,ARRIVAL,E)==1,"city return immediate loop")
    distances={}
    for n,a,b in (("entry_to_gym",ARRIVAL,GYM_FRONT),("gym_to_pier",GYM_FRONT,PRIME_PIER),
                  ("pier_to_hideout",PRIME_PIER,HIDEOUT_FRONT),("hideout_to_gym",HIDEOUT_FRONT,GYM_FRONT)):
        dist=tile_path(world,tiles,a,b)
        require(dist and dist==tile_path(world,tiles,b,a),"unreachable: "+n)
        distances[n]=dist
    return {"dimensions":[W,H],"cells":W*H,"routes":distances,"functional_zones":3,
            "new_ids":0,"event_count":0,"installed_maps":0,"bridge_open":False,
            "native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_CASTELIA_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
