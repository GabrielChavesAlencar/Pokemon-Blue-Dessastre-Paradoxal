"""Source-only Kanto outside layout for the Nacrene approach and museum frontage."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from source_inventory import loads, opening, require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable, tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders
from un04_nacrene_castelia_preflight import prove as reserves
from un04_route3_kanto_source import (CHEREN_POINT, ROUTE_E, ROUTE_N_RESERVED, ROUTE_W_RESERVED,
                                     data_patch, proof as route3)

W,H=42,28
E=(41,17)
E_IN=(40,17)
MUSEUM_FRONT=(20,8)
WEST_STOP=(2,17)
WEST_RESERVED=(0,17)
ROUTE_W_IN=(1,17)

def draw():
    s=opening.layout("Nacrene | rascunho autoral Kanto",W,H,GRASS,exterior=True)
    fill(s,0,2,16,41,18,PATH)
    fill(s,0,17,8,23,16,PATH)
    fill(s,1,15,3,25,7,FENCE)
    fill(s,1,15,4,25,6,ROCK)
    fill(s,1,6,8,12,11,ROCK)
    fill(s,1,28,8,35,12,ROCK)
    fill(s,1,6,21,13,23,TREE)
    fill(s,0,29,20,35,23,WATER)
    for x,y,t in ((16,8,LAMP),(24,8,LAMP),(14,12,FLOWERS),(27,13,FLOWERS),(9,14,TREE)):
        at(s,1,x,y,t)
    at(s,1,*E,0)
    s["access"]=[E]
    s["landmarks"]=[E_IN,MUSEUM_FRONT,WEST_STOP]
    return validate_scene(s)

def probe(archive):
    ids=reserves()["reserved_read_only"]
    require([ids[k] for k in ("route3","nacrene","museum","gym2","pinwheel")] == [4048,4035,4037,4036,4044],
            "expected central reservations missing")
    assets,palette=source_cases(archive)
    tile_table=[None,palette]
    choices=assets["tiles"]
    tokens={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
            TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
            LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    s=draw()
    require(all(t in tokens for row in s["layers"][:2] for t in row),"unknown artistic role")
    world=loads(build_rxdata({**s,"tileset_id":1,"layers":[
        *[[tokens[t] for t in row] for row in s["layers"][:2]],[0]*(W*H)]},b""))
    require(not world.attrs["@events"] and not world.attrs["@encounter_list"] and borders(world,tile_table)=={E},
            "only the hypothetical east entrance belongs in this draft")
    require(all(native_walkable(world,tile_table,(x,y))==walkable(s,x,y) for y in range(H) for x in range(W)),
            "Kanto mask differs from the drawing")
    require(not native_walkable(world,tile_table,WEST_RESERVED),"Pinwheel exit not isolated")
    sample={}
    route3(archive,detached_output=sample)
    baseline=loads(sample["route3"])
    require(borders(baseline,tile_table)=={ROUTE_E},"existing Route 3 draft unexpectedly has an exit")
    hypothetical=deepcopy(baseline)
    data_patch(hypothetical,ROUTE_W_RESERVED,tokens[PATH],0,width=40,height=30)
    require(borders(hypothetical,tile_table)=={ROUTE_E,ROUTE_W_RESERVED} and
            not native_walkable(hypothetical,tile_table,ROUTE_N_RESERVED),"proposed seam unexpectedly opens Wellspring")
    trails={}
    for key,room,arrive,dest in (("route_threshold",hypothetical,ROUTE_W_IN,ROUTE_W_RESERVED),
              ("cheren_to_connection",hypothetical,CHEREN_POINT,ROUTE_W_IN),
              ("nacrene_threshold",world,E_IN,E),("museum_frontage",world,E_IN,MUSEUM_FRONT),
              ("toward_pinwheel_without_opening",world,E_IN,WEST_STOP)):
        dist=tile_path(room,tile_table,arrive,dest)
        require(dist and dist==tile_path(room,tile_table,dest,arrive),"not a reversible path: "+key)
        trails[key]=dist
    require(trails["route_threshold"]==trails["nacrene_threshold"]==1,"threshold loops back to player")
    return {"dimensions":[W,H],"cells":W*H,"reversible_walks":trails,"role":"museum exterior only",
            "existing_route_unchanged":True,"pinwheel_open":False,"wellspring_open":False,
            "events_installed":0,"mounts":0,"new_map_ids":0,"native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_NACRENE_KANTO_OUTSIDE_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
