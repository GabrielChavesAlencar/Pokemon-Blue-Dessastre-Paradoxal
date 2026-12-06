"""Kanto Route 3 design and west exit proposal for Striaton, both in memory."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from source_inventory import loads, opening, require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE, FLOWERS, GRASS, LAMP, PATH, ROCK, TREE, WATER, at, fill, validate_scene, walkable
from un02_route2_passability import native_walkable, tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders
from un03_striaton_dreamyard_preview import CITY_E, CITY_S, CITY_S_IN
from un04_nacrene_castelia_preflight import prove as reserves

CITY_W=(0,14)
CITY_W_IN=(1,14)
WIDTH,HEIGHT=40,30
ROUTE_E=(39,14)
ROUTE_E_IN=(38,14)
ROUTE_W_RESERVED=(0,17)
ROUTE_N_RESERVED=(12,0)
WELLSPRING_STOP=(12,3)
NACRENE_STOP=(2,17)
CHEREN_POINT=(24,14)


def route3():
    scene=opening.layout("Rota 3 | rascunho autoral Kanto",WIDTH,HEIGHT,GRASS,exterior=True)
    fill(scene,0,15,13,39,15,PATH)
    fill(scene,0,2,16,19,18,PATH)
    fill(scene,0,15,13,19,18,PATH)
    fill(scene,0,10,3,14,17,PATH)
    fill(scene,0,4,4,8,11,WATER)
    fill(scene,1,2,5,3,12,TREE)
    fill(scene,1,19,4,28,8,TREE)
    fill(scene,1,19,21,29,24,TREE)
    fill(scene,1,28,17,32,18,FENCE)
    for x,y,tile in ((9,16,ROCK),(32,22,ROCK),(22,16,LAMP),(30,12,FLOWERS),(30,23,FLOWERS)):
        at(scene,1,x,y,tile)
    at(scene,1,*ROUTE_E,0)
    scene["access"]=[ROUTE_E]
    scene["landmarks"]=[ROUTE_E_IN,WELLSPRING_STOP,NACRENE_STOP,CHEREN_POINT]
    return validate_scene(scene)


def data_patch(world,pos,bottom,overlay,*,width,height):
    obj=world.attrs["@data"]
    raw=bytearray(obj.data)
    require((world.attrs["@width"],world.attrs["@height"])==(width,height),"bad geometry frame")
    i=pos[0]+width*pos[1]
    struct.pack_into("<H",raw,20+2*i,bottom)
    struct.pack_into("<H",raw,20+2*(i+width*height),overlay)
    obj.data=bytes(raw)


def proof(archive,*,detached_output=None):
    claims=reserves()
    require(claims["reserved_read_only"]["route3"]==4048,"unexpected Route 3 reservation")
    packed={}
    evidence,palette=source_cases(archive,detached_output=packed)
    tiles=[None,palette]
    city=loads(packed["striaton"][0])
    require(borders(city,tiles)=={CITY_E,CITY_S} and not native_walkable(city,tiles,CITY_W),
            "Striaton west unexpectedly active")
    city_trial=deepcopy(city)
    choices=evidence["tiles"]
    data_patch(city_trial,CITY_W,choices["path"]["tile"],0,width=36,height=28)
    require(borders(city_trial,tiles)=={CITY_E,CITY_S,CITY_W} and
            tile_path(city_trial,tiles,CITY_W_IN,CITY_W)==1,"invalid hypothetical west seam")
    tokens={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],
            WATER:choices["water_barrier"]["tile"],TREE:choices["tree_barrier"]["tile"],
            FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
            LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    route=route3()
    w,h=route["width"],route["height"]
    require(all(tile in tokens for row in route["layers"][:2] for tile in row),"unmapped route token")
    raw=build_rxdata({**route,"tileset_id":1,"layers":[
        *[[tokens[t] for t in row] for row in route["layers"][:2]],[0]*(w*h)]},b"")
    room=loads(raw)
    require(not room.attrs["@events"] and not city_trial.attrs["@events"],"draft emitted events")
    require(all(native_walkable(room,tiles,(x,y))==walkable(route,x,y) for y in range(h) for x in range(w)),
            "Kanto tile mask differs")
    require(borders(room,tiles)=={ROUTE_E} and not any(native_walkable(room,tiles,p)
            for p in (ROUTE_W_RESERVED,ROUTE_N_RESERVED)) and tile_path(room,tiles,ROUTE_E,ROUTE_E_IN)==1,
            "future Wellspring/Nacrene exits were opened")
    walks={}
    for name,world,a,b in (
        ("striaton_west",city_trial,CITY_W_IN,CITY_S_IN),
        ("cheren",room,ROUTE_E_IN,CHEREN_POINT),
        ("wellspring_closed_approach",room,ROUTE_E_IN,WELLSPRING_STOP),
        ("nacrene_closed_approach",room,ROUTE_E_IN,NACRENE_STOP)):
        length=tile_path(world,tiles,a,b)
        require(length and length==tile_path(world,tiles,b,a),"bad route/return at "+name)
        walks[name]=length
    if detached_output is not None:
        detached_output["route3"]=raw
    return {"route_dimensions":[w,h],"cells_compared":w*h,"route3_reference_id":4048,
            "checked_walks":walks,"route3_sha256":sha256(raw).hexdigest(),
            "striaton_proposed_threshold_and_landing":[CITY_W,CITY_W_IN],
            "route3_proposed_threshold_and_landing":[ROUTE_E,ROUTE_E_IN],
            "striaton_existing_west_closed":True,"north_and_west_of_route3_closed":True,
            "new_map_ids":0,"event_count":0,"map_mounts":0,"engine_tested":False,
            "archive_graphics_uploaded":0,"published":False}


if __name__=="__main__":
    print("UNOVA_UN04_ROUTE3_KANTO_WEST_SEAM_SOURCE_ONLY",
          json.dumps(proof(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
