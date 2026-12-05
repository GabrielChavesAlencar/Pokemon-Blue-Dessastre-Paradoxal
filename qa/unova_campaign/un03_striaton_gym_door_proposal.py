"""Read-only candidate doorway for two author-drawn Striaton diagrams."""
from copy import deepcopy

from generate_sinnoh_original_j10a import at
from source_inventory import require
from un02_route2_passability import native_walkable, tile_path
from un03_striaton_dreamyard_passability import borders, map_objects, palette, validate_palette
from un03_striaton_dreamyard_preview import CITY_E_IN, CITY_S_IN, GYM_VIEW, striaton
from un03_striaton_gym_floorplan import ENTRY, HEIGHT, LEADER_TALK
from un03_striaton_gym_native_geometry import geometry_variant

CITY_DOOR=(22,6)
CITY_LANDING=(22,7)
GYM_DOOR=(ENTRY[0],HEIGHT-1)


def inspect():
    png,_,tiles=palette()
    validate_palette(tiles)
    city=striaton()
    gym=geometry_variant(0)
    edited_city,edited_gym=deepcopy(city),deepcopy(gym)
    at(edited_city,1,*CITY_DOOR,0)
    at(edited_gym,1,*GYM_DOOR,0)
    worlds=map_objects({"city_original":city,"gym_original":gym,
                        "city_proposed":edited_city,"gym_proposed":edited_gym},png)
    old_city,old_gym=worlds["city_original"],worlds["gym_original"]
    new_city,new_gym=worlds["city_proposed"],worlds["gym_proposed"]
    require(not native_walkable(old_city,tiles,CITY_DOOR) and
            not native_walkable(old_gym,tiles,GYM_DOOR),"an original drawing already has the new access")
    require(CITY_DOOR!=CITY_LANDING and GYM_DOOR!=ENTRY and
            tile_path(new_city,tiles,CITY_LANDING,CITY_DOOR)==1 and
            tile_path(new_gym,tiles,ENTRY,GYM_DOOR)==1,"a candidate arrives on the threshold or is blocked")
    require(tile_path(new_gym,tiles,ENTRY,LEADER_TALK) is None,"foyer bypasses unopened curtains")
    require(borders(new_city,tiles)==borders(old_city,tiles) and
            not borders(old_gym,tiles) and borders(new_gym,tiles)=={GYM_DOOR},
            "a diagram gained another external exit")
    walks={symbol:tile_path(new_city,tiles,CITY_LANDING,xy) for symbol,xy in
           (("route2",CITY_S_IN),("dreamyard",CITY_E_IN),("plaza",GYM_VIEW))}
    require(all(isinstance(d,int) and d>0 for d in walks.values()),"gym diagram isolates the plaza or another route")
    require(all(not w.attrs["@events"] and not w.attrs["@encounter_list"] for w in worlds.values()),
            "only symbolic doors are permitted")
    return {"directions":[{"from":"CITY","threshold":CITY_DOOR,"to":"GYM","landing":ENTRY},
                          {"from":"GYM","threshold":GYM_DOOR,"to":"CITY","landing":CITY_LANDING}],
            "city_walk_lengths":walks,"leader_still_blocked":True,
            "maps_mounted":0,"map_ids_allocated":0,"event_count":0,"native_tested":False,"published":False}
