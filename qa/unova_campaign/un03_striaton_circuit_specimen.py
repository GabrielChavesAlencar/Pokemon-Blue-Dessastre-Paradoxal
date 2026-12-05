"""Unindexed collision specimens of the Striaton circulation circuit."""
from copy import deepcopy

from generate_sinnoh_original_j10a import at
from source_inventory import loads, require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_draft import NORTH_CLOSED_EDGE, SOUTH, route_drawing
from un02_route2_passability import native_walkable, tile_path
from un03_striaton_blocked_itinerary import D,G,ITINERARY,LINKS,R,S,YARD_STOP
from un03_striaton_dreamyard_passability import LOCAL_TILESET_SLOT
from un03_striaton_dreamyard_preview import preview
from un03_striaton_gym_door_proposal import CITY_DOOR,GYM_DOOR
from un03_striaton_gym_floorplan import ENTRY,GUIDE_TALK,LEADER_TALK
from un03_striaton_gym_native_geometry import geometry_variant

ALIASES={R:b"route",S:b"city",G:b"gym",D:b"yard"}


def build_circuit(png,tiles):
    _,raw=preview()
    drawings=deepcopy(raw)
    drawings[G]=geometry_variant(0)
    at(drawings[S],1,*CITY_DOOR,0)
    at(drawings[G],1,*GYM_DOOR,0)
    files={}
    worlds={}
    masks={}
    for code,scene in [*drawings.items(),("ORIGINAL",route_drawing())]:
        alias=ALIASES.get(code,b"route-closed")
        scene["layers"][2]=[0]*(scene["width"]*scene["height"])
        unindexed=build_rxdata({**scene,"tileset_id":LOCAL_TILESET_SLOT},png)
        world=loads(unindexed)
        require(not world.attrs["@events"] and not world.attrs["@encounter_list"],"native event in specimen")
        files[alias.decode("ascii")+".dat"]=unindexed
        worlds[alias]=world
        masks[alias]=[native_walkable(world,tiles,(x,y))
                      for y in range(scene["height"]) for x in range(scene["width"])]
    require(not native_walkable(worlds[b"route-closed"],tiles,NORTH_CLOSED_EDGE),
            "closed Route 2 specimen has an active north edge")
    ports={}
    for left,right in LINKS:
        for (src,threshold,landing),(dst,_dst_threshold,dst_landing) in ((left,right),(right,left)):
            ports[(src,dst)]=(threshold,landing,dst_landing)

    origin=(SOUTH[0],SOUTH[1]-1)
    point=origin
    visits={G:GUIDE_TALK,D:YARD_STOP}
    rows=[]
    for src,dst in ITINERARY:
        threshold,return_landing,next_landing=ports[(src,dst)]
        waypoints=[visits[src],threshold] if src in visits else [threshold]
        steps=0
        for goal in waypoints:
            length=tile_path(worlds[ALIASES[src]],tiles,point,goal)
            require(length is not None and length>0,"unreachable specimen threshold")
            steps+=length
            point=goal
        require(tile_path(worlds[ALIASES[src]],tiles,threshold,return_landing)==1,
                "symbolic threshold does not preserve local return")
        rows.append([ALIASES[src],ALIASES[dst],list(threshold),list(return_landing),list(next_landing),
                     [list(goal) for goal in waypoints],steps])
        point=next_landing
    back=tile_path(worlds[b"route"],tiles,point,origin)
    require(back and tile_path(worlds[b"gym"],tiles,ENTRY,LEADER_TALK) is None,
            "lost exit route or bypassed gym curtains")
    proof={b"start":list(origin),b"gate_north":list(NORTH_CLOSED_EDGE),b"gym_entry":list(ENTRY),
           b"gym_leader":list(LEADER_TALK),b"masks":masks,b"legs":rows,b"home":back}
    return files,proof
