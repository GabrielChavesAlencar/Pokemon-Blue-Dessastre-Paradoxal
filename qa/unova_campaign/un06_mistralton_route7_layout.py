"""Authored Kanto Mistralton and Route 7 plants only; no physical exits installed."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders

MOUTH=(21,34)
CITY_ROUTE7=(43,18)
ROUTE_WEST=(0,24)
TOWER=(16,0)
MOUNTAIN=(39,15)

def city():
    s=opening.layout("Mistralton | aeroporto autoral Kanto",44,35,GRASS,exterior=True)
    fill(s,0,19,11,23,34,PATH)
    fill(s,0,6,8,37,10,PATH)
    fill(s,0,9,10,22,14,PATH)
    fill(s,0,21,17,43,19,PATH)
    fill(s,0,31,1,33,17,PATH)
    fill(s,1,3,5,5,14,TREE)
    fill(s,1,31,23,36,28,FENCE)
    fill(s,1,8,24,13,28,ROCK)
    fill(s,0,26,27,30,31,WATER)
    for x,y,t in ((10,9,LAMP),(17,8,LAMP),(25,15,FLOWERS),(32,22,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*MOUTH,0)
    s["access"]=[MOUTH]
    s["landmarks"]=[(21,33),(17,12),(34,9),(42,18)]
    return validate_scene(s)

def route():
    s=opening.layout("Rota 7 | corredores autorais Kanto",40,34,GRASS,exterior=True)
    fill(s,0,11,24,13,33,PATH)
    fill(s,0,12,22,28,25,PATH)
    fill(s,0,15,1,17,23,PATH)
    fill(s,0,16,14,38,16,PATH)
    fill(s,0,3,18,8,23,WATER)
    fill(s,1,24,8,29,11,TREE)
    fill(s,1,28,23,32,27,FENCE)
    fill(s,1,5,8,10,12,ROCK)
    for x,y,t in ((10,23,LAMP),(18,7,FLOWERS),(28,15,LAMP)):
        at(s,1,x,y,t)
    at(s,1,*ROUTE_WEST,0)
    fill(s,0,0,24,13,25,PATH)
    s["access"]=[ROUTE_WEST]
    s["landmarks"]=[(1,24),(16,1),(38,15)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for slug,mid in (("mistralton_city",4032),("route_07",4052),("celestial_tower",4012),("mistralton_gym",4033),("twist_mountain",4069)):
        info=reg["unova:bw:"+slug]
        require((info["id"],info["owner"],info["state"])==(mid,"unova","reserved"),"wrong reserved reference")
    e,palette=source_cases(archive)
    tiles=[None,palette]
    ids=e["tiles"]
    mapping={0:0,GRASS:ids["grass"]["tile"],PATH:ids["path"]["tile"],WATER:ids["water_barrier"]["tile"],
        TREE:ids["tree_barrier"]["tile"],FENCE:ids["fence_barrier"]["tile"],ROCK:ids["rock_barrier"]["tile"],
        LAMP:ids["trim_passable"]["tile"],FLOWERS:ids["flower_passable"]["tile"]}
    results={}
    for label,s,entry,inert in (("mistralton",city(),MOUTH,(CITY_ROUTE7,)),
                                ("route7",route(),ROUTE_WEST,(TOWER,MOUNTAIN))):
        w,h=s["width"],s["height"]
        raw=build_rxdata({**s,"tileset_id":1,"layers":[
            *[[mapping[t] for t in layer] for layer in s["layers"][:2]],[0]*(w*h)]},b"")
        data=loads(raw)
        require(borders(data,tiles)=={entry} and not data.attrs["@events"] and not data.attrs["@encounter_list"],
                "outdoor connection accidentally active")
        require(all(not native_walkable(data,tiles,p) for p in inert),"future route breached")
        require(all(native_walkable(data,tiles,(x,y))==walkable(s,x,y) for y in range(h) for x in range(w)),
                "terrain disagrees with Kanto collision")
        start,*goals=s["landmarks"]
        steps=[tile_path(data,tiles,start,target) for target in goals]
        require(all(v and v==tile_path(data,tiles,target,start) for v,target in zip(steps,goals)),
                "missing or unsafe reverse path")
        if detached is not None:
            detached[label]=raw
        results[label]={"dimensions":[w,h],"cells":w*h,"round_trip_walks":steps,"reserved_portals_closed":len(inert)}
    return {"regional_locations":results,"engine_tested":False,"stories_installed":False,"campaign_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN06_MISTRALTON_ROUTE7_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
