"""An isolated Castelia hideout room appended to the existing city reference, not a free MapID."""
import json
from pathlib import Path
import sys

from source_inventory import loads, require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,fill,at,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders
from un04_castelia_kanto_layout import (ARRIVAL,E,HIDEOUT_FRONT,W,H as CITY_H,draw as draw_city,probe as prove_city)
from un04_nacrene_castelia_preflight import prove as registry

H=58
INSIDE=(17,52)
INSIDE_EXIT=(17,53)
STORY_POINT=(17,45)
FLOOR_REWARD=(23,49)
OUTSIDE_LANDING=(17,17)

def geometry():
    base=draw_city()
    extra=W*(H-CITY_H)
    scene={**base,"height":H,"layers":[base["layers"][0]+[GRASS]*extra,
                                        base["layers"][1]+[ROCK]*extra,
                                        base["layers"][2]+[0]*extra]}
    # Empty moat of solid terrain separates the appended interior from the streets.
    fill(scene,0,8,42,27,54,PATH)
    fill(scene,1,8,42,27,54,0)
    fill(scene,1,10,44,13,46,FENCE)
    fill(scene,1,22,43,25,46,FENCE)
    fill(scene,1,10,49,12,49,ROCK)
    for x,y in ((15,43),(20,43),(20,52)):
        at(scene,1,x,y,LAMP)
    for p in (INSIDE,INSIDE_EXIT,STORY_POINT,FLOOR_REWARD,OUTSIDE_LANDING):
        require(walkable(scene,*p),"hideout marker lands on an obstacle")
    return scene

def proof(archive,*,detached=None):
    require(registry()["reserved_read_only"]["castelia"]==4010,"Castelia reservation drifted")
    require(prove_city(archive)["event_count"]==0,"Castelia exterior draft already has events")
    report,palette=source_cases(archive)
    art=report["tiles"]
    tiles=[None,palette]
    token={0:0,GRASS:art["grass"]["tile"],PATH:art["path"]["tile"],WATER:art["water_barrier"]["tile"],
           TREE:art["tree_barrier"]["tile"],FENCE:art["fence_barrier"]["tile"],ROCK:art["rock_barrier"]["tile"],
           LAMP:art["trim_passable"]["tile"],FLOWERS:art["flower_passable"]["tile"]}
    scene=geometry()
    raw=build_rxdata({**scene,"tileset_id":1,"layers":[
        *[[token[i] for i in row] for row in scene["layers"][:2]],[0]*(W*H)]},b"")
    world=loads(raw)
    require(not world.attrs["@events"] and not world.attrs["@encounter_list"] and borders(world,tiles)=={E},
            "interior became an unapproved passage or event")
    require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for y in range(H) for x in range(W)),
            "Kanto passability does not match the floorplan")
    require(tile_path(world,tiles,ARRIVAL,INSIDE)is None and
            tile_path(world,tiles,INSIDE,OUTSIDE_LANDING)is None,"walkable bypass into hideout")
    trails={}
    for label,a,b in (
        ("street_front",ARRIVAL,HIDEOUT_FRONT),("exterior_landing",OUTSIDE_LANDING,HIDEOUT_FRONT),
        ("interior_exit",INSIDE,INSIDE_EXIT),("until_munna_scene",INSIDE,STORY_POINT),("floor_pickup",STORY_POINT,FLOOR_REWARD)):
        n=tile_path(world,tiles,a,b)
        require(n and n==tile_path(world,tiles,b,a),"unsafe hideout walk "+label)
        trails[label]=n
    require(trails["exterior_landing"]==trails["interior_exit"]==1,"potential return trigger loop")
    if detached is not None:
        detached["city_hideout"]=raw
    return {"dimensions":[W,H],"cells_checked":W*H,"castelia_id_reference":4010,
            "hideout_disconnected_until_warp":True,"trails":trails,"new_ids":0,"map_mounts":0,"events":0,
            "native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_CASTELIA_KANTO_HIDEOUT_LAYOUT_SOURCE_ONLY",
          json.dumps(proof(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
