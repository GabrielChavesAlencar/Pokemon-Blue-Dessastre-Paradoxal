"""Authored Kanto Desert Resort approach for the story detour only."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders


W,H=44,34
RELIC=(22,0)
SOUTH=(22,33)
START=(22,32)
RUINS=(22,1)

def resort():
    s=opening.layout("Desert Resort | acesso autoral Kanto",W,H,PATH,exterior=True)
    fill(s,0,2,2,41,31,GRASS)
    fill(s,0,19,1,24,32,PATH)
    fill(s,0,15,15,34,18,PATH)
    fill(s,0,4,22,12,27,WATER)
    fill(s,1,5,5,12,9,ROCK)
    fill(s,1,30,6,39,11,ROCK)
    fill(s,1,13,5,15,11,FENCE)
    fill(s,1,34,22,39,27,TREE)
    for x,y,t in ((21,9,LAMP),(25,12,FLOWERS),(29,16,LAMP),(30,17,FLOWERS)):
        at(s,1,x,y,t)
    s["access"]=[START]
    s["landmarks"]=[RUINS,(22,18),(33,16),(19,30)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("desert_resort",4016),("relic_castle",4046),("nacrene_city",4035),("ns_castle",4040)):
        row=maps["unova:bw:"+key]
        require((row["owner"],row["id"],row["state"])==(mid,"unova","reserved"),"wrong Desert Resort or Relic reference")
    src,palette=source_cases(archive)
    c=src["tiles"]
    types={0:0,GRASS:c["grass"]["tile"],PATH:c["path"]["tile"],WATER:c["water_barrier"]["tile"],
           TREE:c["tree_barrier"]["tile"],FENCE:c["fence_barrier"]["tile"],ROCK:c["rock_barrier"]["tile"],
           LAMP:c["trim_passable"]["tile"],FLOWERS:c["flower_passable"]["tile"]}
    scene=resort()
    raw=build_rxdata({**scene,"tileset_id":1,"layers":[
        *[[types[t] for t in plane] for plane in scene["layers"][:2]],[0]*(W*H)]},b"")
    world=loads(raw)
    tiles=[None,palette]
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "story approach or return already active")
    require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for y in range(H) for x in range(W)),
            "Kanto source passability disagreement")
    legs=scene["landmarks"]
    steps=[tile_path(world,tiles,START,p) for p in legs]
    require(all(n and n==tile_path(world,tiles,p,START) for p,n in zip(legs,steps)),"unsafe Ruins approach or return")
    if detached is not None:
        detached["desert_resort"]=raw
    return {"map_reference":4016,"cells":W*H,"dry_round_trip_steps":steps,
            "spell_or_weather_active":False,"ruins_gateway_closed":True,"story_active":False,
            "engine_tested":False,"campaign_active":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_DESERT_RESORT_KANTO_ROUTE_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
