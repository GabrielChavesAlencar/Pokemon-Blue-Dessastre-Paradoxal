"""Neutral route and badge-check apron authoring; no trainers or badge gates installed."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders


W,H=48,36
CITY=(24,35)
BADGES=(40,0)
ENTRY=(24,34)
APRON=(40,1)
RIVAL=(29,17)

def route():
    s=opening.layout("Rota 10 | subida autoral Kanto",W,H,GRASS,exterior=True)
    fill(s,0,22,16,26,34,PATH)
    fill(s,0,23,16,41,18,PATH)
    fill(s,0,39,1,41,17,PATH)
    fill(s,0,4,20,15,27,WATER)
    fill(s,1,5,6,11,12,TREE)
    fill(s,1,17,5,29,9,ROCK)
    fill(s,1,32,24,42,30,FENCE)
    for x,y,t in ((8,16,LAMP),(18,16,FLOWERS),(25,15,LAMP),(29,19,FLOWERS),(40,14,LAMP)):
        at(s,1,x,y,t)
    s["access"]=[ENTRY]
    s["landmarks"]=[RIVAL,APRON,(22,26),(40,17)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("opelucid_city",4041),("route_10",4055),("victory_road",4074),("pokemon_league",4045),("ns_castle",4040)):
        row=maps["unova:bw:"+key]
        require((row["owner"],row["id"],row["state"])==("unova",mid,"reserved"),"unexpected Route 10 record")
    src,palette=source_cases(archive)
    c=src["tiles"]
    types={0:0,GRASS:c["grass"]["tile"],PATH:c["path"]["tile"],WATER:c["water_barrier"]["tile"],
           TREE:c["tree_barrier"]["tile"],FENCE:c["fence_barrier"]["tile"],ROCK:c["rock_barrier"]["tile"],
           LAMP:c["trim_passable"]["tile"],FLOWERS:c["flower_passable"]["tile"]}
    scene=route()
    raw=build_rxdata({**scene,"tileset_id":1,"layers":[
        *[[types[t] for t in plane] for plane in scene["layers"][:2]],[0]*(W*H)]},b"")
    world=loads(raw)
    tiles=[None,palette]
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "Route 10 must have no active threshold or NPC encounter")
    require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for y in range(H) for x in range(W)),
            "pinned Kanto terrain mismatch")
    require(all(not native_walkable(world,tiles,p) for p in (CITY,BADGES)),"route boundary opened prematurely")
    roads=scene["landmarks"]
    distance=[tile_path(world,tiles,ENTRY,p) for p in roads]
    require(all(n and n==tile_path(world,tiles,p,ENTRY) for p,n in zip(roads,distance)),"dry return is not reversible")
    if detached is not None:
        detached["route10"]=raw
    return {"cells":W*H,"round_trip_steps":distance,"reference_id":4055,"candidate_rival_spot":RIVAL,
            "closed_badge_check_apron":BADGES,"badge_checks_attached":0,"rival_or_bianca_active":False,
            "league_open":False,"engine_tested":False,"campaign_active":False,"castle_active":False,
            "published":False}

if __name__=="__main__":
    print("UNOVA_UN07_ROUTE10_KANTO_NEUTRAL_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
