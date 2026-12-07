"""An authored Opelucid City approach using only the immutable Kanto atlas."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders


W,H=46,36
WEST=(0,18)
NORTH=(23,0)
GYM=(32,9)
START=(1,18)
NORTH_APRON=(23,1)
TOWN=(23,18)

def city():
    s=opening.layout("Opelucid White | praça autoral Kanto",W,H,GRASS,exterior=True)
    fill(s,0,1,17,41,19,PATH)
    fill(s,0,22,1,24,31,PATH)
    fill(s,0,23,9,33,10,PATH)
    fill(s,0,11,23,18,28,WATER)
    fill(s,1,4,7,10,12,TREE)
    fill(s,1,31,23,39,27,FENCE)
    fill(s,1,34,4,38,6,ROCK)
    for x,y,t in ((8,16,LAMP),(18,16,FLOWERS),(25,16,FLOWERS),(29,17,LAMP),(33,11,LAMP)):
        at(s,1,x,y,t)
    at(s,1,*GYM,FENCE)
    s["access"]=[START]
    s["landmarks"]=[TOWN,NORTH_APRON,(32,10),(23,30)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("route_09",4054),("opelucid_city",4041),("opelucid_gym",4042),
                    ("route_10",4055),("ns_castle",4040)):
        row=maps["unova:bw:"+key]
        require((row["owner"],row["id"],row["state"])==("unova",mid,"reserved"),"wrong Opelucid City reservation")
    src,palette=source_cases(archive)
    c=src["tiles"]
    types={0:0,GRASS:c["grass"]["tile"],PATH:c["path"]["tile"],WATER:c["water_barrier"]["tile"],
           TREE:c["tree_barrier"]["tile"],FENCE:c["fence_barrier"]["tile"],ROCK:c["rock_barrier"]["tile"],
           LAMP:c["trim_passable"]["tile"],FLOWERS:c["flower_passable"]["tile"]}
    scene=city()
    raw=build_rxdata({**scene,"tileset_id":1,"layers":[
        *[[types[t] for t in plane] for plane in scene["layers"][:2]],[0]*(W*H)]},b"")
    world=loads(raw)
    tiles=[None,palette]
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "unexpected open Opelucid door or event")
    require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for y in range(H) for x in range(W)),
            "the stock Kanto palette changed the traversable footprint")
    require(all(not native_walkable(world,tiles,p) for p in (WEST,NORTH,GYM)),"candidate threshold opened early")
    roads=scene["landmarks"]
    distances=[tile_path(world,tiles,START,p) for p in roads]
    require(all(n and n==tile_path(world,tiles,p,START) for p,n in zip(roads,distances)),"unsafe Opelucid approach")
    if detached is not None:
        detached["opelucid_city"]=raw
    return {"cells":W*H,"round_trip_path_steps":distances,"map_reference":4041,"native_tested":False,
            "reserved_boundaries_closed":True,"npc_houses_created":0,"iris_active":False,"route10_open":False,
            "archives_or_images_uploaded":0,"campaign_active":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_OPELUCID_WHITE_CITY_KANTO_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
