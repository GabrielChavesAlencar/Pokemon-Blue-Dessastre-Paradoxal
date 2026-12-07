"""Neutral Kanto Route 8 candidate; no map loaded, story or portals."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders

W,H=44,30
WEST=(0,15)
EAST=(43,15)
MOOR=(24,0)
BACK=(1,15)
MID=(23,15)
BRIDGE=(42,15)

def route():
    s=opening.layout("Rota 8 | áreas úmidas autorais Kanto",W,H,GRASS,exterior=True)
    fill(s,0,1,14,42,16,PATH)
    fill(s,0,21,1,25,14,PATH)
    fill(s,0,9,16,12,24,PATH)
    fill(s,0,30,16,32,24,PATH)
    fill(s,0,3,3,16,11,WATER)
    fill(s,0,28,3,40,12,WATER)
    fill(s,0,15,21,26,26,WATER)
    fill(s,1,4,23,7,26,TREE)
    fill(s,1,36,21,40,25,ROCK)
    fill(s,1,17,5,19,9,FENCE)
    for x,y,t in ((10,13,LAMP),(17,17,FLOWERS),(29,17,LAMP),(33,13,FLOWERS)):
        at(s,1,x,y,t)
    # Terrain validator starts inside the map; this is not a doorway.
    s["access"]=[BACK]
    s["landmarks"]=[BACK,MID,BRIDGE,(24,1),(11,24),(31,24)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("icirrus_city",4024),("route_08",4053),("moor_of_icirrus",4034),
                    ("tubeline_bridge",4068),("route_09",4054),("dragonspiral_tower",4017),("ns_castle",4040)):
        row=reg["unova:bw:"+key]
        require((row["id"],row["owner"],row["state"])==(mid,"unova","reserved"),"UN07 reference changed: "+key)
    stock,palette=source_cases(archive)
    stock_ids=stock["tiles"]
    tile={0:0,GRASS:stock_ids["grass"]["tile"],PATH:stock_ids["path"]["tile"],WATER:stock_ids["water_barrier"]["tile"],
          TREE:stock_ids["tree_barrier"]["tile"],FENCE:stock_ids["fence_barrier"]["tile"],ROCK:stock_ids["rock_barrier"]["tile"],
          LAMP:stock_ids["trim_passable"]["tile"],FLOWERS:stock_ids["flower_passable"]["tile"]}
    data=route()
    raw=build_rxdata({**data,"tileset_id":1,"layers":[
        *[[tile[k] for k in level] for level in data["layers"][:2]],[0]*(W*H)]},b"")
    native=loads(raw)
    tiles=[None,palette]
    require(not borders(native,tiles) and not native.attrs["@events"] and not native.attrs["@encounter_list"],
            "Rota 8 source opened a border, warps, or wild encounters")
    require(all(native_walkable(native,tiles,(x,y))==walkable(data,x,y) for y in range(H) for x in range(W)),
            "Rota 8 simulated and Kanto stock collision disagree")
    legs=[(BACK,MID),(MID,BRIDGE),(MID,(24,1)),(MID,(11,24)),(MID,(31,24))]
    distances=[tile_path(native,tiles,a,b) for a,b in legs]
    require(all(d and tile_path(native,tiles,b,a)==d for (a,b),d in zip(legs,distances)),
            "neutral dry path cannot be retraced")
    require(all(not native_walkable(native,tiles,point) for point in (WEST,EAST,MOOR,(8,8),(35,8),(20,24))),
            "unexpected route opening or wetland shortcut")
    if detached is not None:
        detached["route8"]=raw
    return {"route_reference":4053,"dimensions":[W,H],"cells":W*H,"dry_roundtrip_distances":distances,
            "portals_installed":False,"moor_active":False,"tubeline_active":False,"dragonspiral_active":False,
            "weather_or_surf_active":False,"world_bytes_emitted":0,"story_installed":False,
            "engine_tested":False,"campaign_active":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_ROUTE8_KANTO_DRY_CORRIDOR_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
