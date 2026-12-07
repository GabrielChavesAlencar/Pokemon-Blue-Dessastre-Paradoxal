"""Neutral League plaza; no Elite, champion or castle doors."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders


W,H=38,30
VICTORY=(19,29)
ENTRY=(19,28)
HALL=(19,5)

def plaza():
    s=opening.layout("Liga de Unova | pátio autoral Kanto",W,H,GRASS,exterior=True)
    fill(s,0,16,5,22,28,PATH)
    fill(s,0,7,13,31,17,PATH)
    fill(s,0,4,20,12,25,WATER)
    fill(s,1,3,4,8,9,TREE)
    fill(s,1,28,4,34,9,ROCK)
    fill(s,1,13,3,25,5,FENCE)
    for x,y,t in ((16,8,LAMP),(22,8,LAMP),(13,13,FLOWERS),(23,18,FLOWERS),(29,18,LAMP)):
        at(s,1,x,y,t)
    s["access"]=[ENTRY]
    s["landmarks"]=[(19,6),(10,15),(29,15)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("victory_road",4074),("pokemon_league",4045),("ns_castle",4040)):
        row=maps["unova:bw:"+key]
        require((row["owner"],row["id"],row["state"])==("unova",mid,"reserved"),"wrong Victory Road or League reservation")
    src,palette=source_cases(archive)
    c=src["tiles"]
    types={0:0,GRASS:c["grass"]["tile"],PATH:c["path"]["tile"],WATER:c["water_barrier"]["tile"],
           TREE:c["tree_barrier"]["tile"],FENCE:c["fence_barrier"]["tile"],ROCK:c["rock_barrier"]["tile"],
           LAMP:c["trim_passable"]["tile"],FLOWERS:c["flower_passable"]["tile"]}
    scene=plaza()
    raw=build_rxdata({**scene,"tileset_id":1,"layers":[
        *[[types[t] for t in plane] for plane in scene["layers"][:2]],[0]*(W*H)]},b"")
    world=loads(raw)
    tiles=[None,palette]
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "end of UN07 accepts only a neutral League plaza")
    require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for y in range(H) for x in range(W)),
            "stock Kanto plaza collision differs from plan")
    require(all(not native_walkable(world,tiles,p) for p in (VICTORY,HALL)),"an uncertified hallway opened")
    paths=scene["landmarks"]
    legs=[tile_path(world,tiles,ENTRY,p) for p in paths]
    require(all(n and n==tile_path(world,tiles,p,ENTRY) for p,n in zip(paths,legs)),"unsafe League plaza return")
    if detached is not None:
        detached["league_plaza"]=raw
    return {"map_reference":4045,"cells":W*H,"round_trip_steps":legs,"victory_road_connected":False,
            "elite_active":False,"alder_active":False,"castle_active":False,"engine_tested":False,
            "campaign_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_LEAGUE_PLAZA_KANTO_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
