"""Cross-map walk-plan using only sealed, unpublished candidate geometry in memory."""
from copy import deepcopy

from generate_sinnoh_original_j10a import at
from source_inventory import require
from un02_route2_draft import NORTH_CLOSED_EDGE, NORTH_STOP, SOUTH, route_drawing
from un02_route2_passability import native_walkable, tile_path
from un03_striaton_dreamyard_passability import map_objects, palette, validate_palette
from un03_striaton_dreamyard_preview import (CITY_E, CITY_E_IN, CITY_S, CITY_S_IN, D, R, S,
                                             YARD_STOP, YARD_W, YARD_W_IN, preview)
from un03_striaton_gym_door_proposal import CITY_DOOR, CITY_LANDING, GYM_DOOR
from un03_striaton_gym_floorplan import ENTRY, GUIDE_TALK, LEADER_TALK
from un03_striaton_gym_native_geometry import geometry_variant

G="UNOVA_STRIATON_GYM"
LINKS=(
    ((R,NORTH_CLOSED_EDGE,NORTH_STOP),(S,CITY_S,CITY_S_IN)),
    ((S,CITY_DOOR,CITY_LANDING),(G,GYM_DOOR,ENTRY)),
    ((S,CITY_E,CITY_E_IN),(D,YARD_W,YARD_W_IN)),
)
ITINERARY=((R,S),(S,G),(G,S),(S,D),(D,S),(S,R))


def inspect():
    _,raw=preview()
    scenes=deepcopy(raw)
    scenes[G]=geometry_variant(0)
    at(scenes[S],1,*CITY_DOOR,0)
    at(scenes[G],1,*GYM_DOOR,0)
    png,_,tiles=palette()
    validate_palette(tiles)
    worlds=map_objects(scenes,png)
    original=map_objects({R:route_drawing()},png)[R]
    require(not native_walkable(original,tiles,NORTH_CLOSED_EDGE),"old Route 2 must stay shut")
    require(all(not w.attrs["@events"] and not w.attrs["@encounter_list"] for w in worlds.values()),
            "itinerary may not mount native events or encounters")
    ports={}
    for left,right in LINKS:
        for (source,threshold,arrival),(dest,dest_threshold,dest_arrival) in ((left,right),(right,left)):
            require((source,dest) not in ports and threshold!=arrival and dest_threshold!=dest_arrival,
                    "ambiguous entrance or forced immediate return")
            require(tile_path(worlds[source],tiles,arrival,threshold)==1 and
                    tile_path(worlds[dest],tiles,dest_arrival,dest_threshold)==1,"unsafe symbolic doorway")
            ports[(source,dest)]=(threshold,dest_arrival)
    require(len(ports)==6 and set(ports)==set(ITINERARY),"expected three reciprocal pairs")
    visits={G:GUIDE_TALK,D:YARD_STOP}
    current=(SOUTH[0],SOUTH[1]-1)
    legs=[]
    for source,dest in ITINERARY:
        threshold,dest_arrival=ports[(source,dest)]
        waypoints=[visits[source],threshold] if source in visits else [threshold]
        steps=0
        for goal in waypoints:
            length=tile_path(worlds[source],tiles,current,goal)
            require(length is not None and length>0,"symbolic itinerary has a disconnected stop")
            steps+=length
            current=goal
        legs.append({"from":source,"to":dest,"steps":steps})
        current=dest_arrival
    return_distance=tile_path(worlds[R],tiles,current,(SOUTH[0],SOUTH[1]-1))
    require(return_distance is not None and return_distance>0 and
            tile_path(worlds[G],tiles,ENTRY,LEADER_TALK) is None,
            "missing southern return or unlocked leader")
    return {"legs":legs,"return_to_route2_south":return_distance,"leader_locked":True,
            "original_north_closed":True,"map_ids_allocated":0,"maps_mounted":0,
            "native_tested":False,"published":False}
