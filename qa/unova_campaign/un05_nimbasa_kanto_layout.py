"""Initial Nimbasa Kanto layout with southern arrival and park, not a campaign mount."""
from pathlib import Path
import json
import sys

from source_inventory import loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders
from un04_route3_kanto_source import data_patch
from un05_nimbasa_driftveil_preflight import probe as refs
from un05_route4_kanto_layout import NORTH,W as ROUTE_W,H as ROUTE_H,probe as route4

W,H=46,38
SOUTH=(21,37)
ARRIVAL=(21,36)
DAYCARE=(21,31)
MUSICAL=(14,10)
PARK=(34,25)
GYM=(35,14)
WEST_RESERVED=(0,13)
WEST_STOP=(2,13)
ROUTE4_RETURN=(21,1)

def draw():
    s=opening.layout("Nimbasa | cidade e parque Kanto",W,H,GRASS,exterior=True)
    fill(s,0,19,12,23,37,PATH)
    fill(s,0,2,12,41,14,PATH)
    fill(s,0,12,9,16,13,PATH)
    fill(s,0,22,22,40,26,PATH)
    fill(s,0,33,13,37,26,PATH)
    fill(s,0,31,29,40,32,WATER)
    fill(s,1,7,7,11,11,ROCK)
    fill(s,1,29,8,37,11,ROCK)
    fill(s,1,27,29,29,33,TREE)
    fill(s,1,26,19,28,21,FENCE)
    fill(s,1,35,27,41,28,FENCE)
    for x,y,t in ((33,24,LAMP),(39,24,LAMP),(23,15,FLOWERS),(10,17,FLOWERS),(15,30,ROCK)):
        at(s,1,x,y,t)
    at(s,1,*SOUTH,0)
    s["access"]=[SOUTH]
    s["landmarks"]=[ARRIVAL,DAYCARE,MUSICAL,PARK,GYM,WEST_STOP]
    return validate_scene(s)

def probe(archive,*,detached=None):
    res=refs()["references"]
    require([res[k] for k in ("route_04","nimbasa_city","nimbasa_gym","route_05")]==[4049,4038,4039,4050],
            "unexpected Nimbasa reservations")
    source={}
    require(not route4(archive,detached=source)["nimbasa_open"],"Route 4 north unexpectedly open")
    art,palette=source_cases(archive)
    tiles=[None,palette]
    choices=art["tiles"]
    mapping={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
             TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
             LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    other=loads(source["route4"])
    require(not native_walkable(other,tiles,NORTH),"unverified ending active")
    data_patch(other,NORTH,mapping[PATH],0,width=ROUTE_W,height=ROUTE_H)
    require(tile_path(other,tiles,ROUTE4_RETURN,NORTH)==1,"arrival and return trigger overlap")
    plan=draw()
    asset=build_rxdata({**plan,"tileset_id":1,"layers":[
        *[[mapping[n] for n in row] for row in plan["layers"][:2]],[0]*(W*H)]},b"")
    world=loads(asset)
    require(borders(world,tiles)=={SOUTH} and not native_walkable(world,tiles,WEST_RESERVED) and
            not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "the amusement park layout opened Route 5 or installed events")
    require(all(native_walkable(world,tiles,(x,y))==walkable(plan,x,y) for y in range(H) for x in range(W)),
            "wrong Kanto city mask")
    paths={}
    for name,a,b in (("south_threshold",ARRIVAL,SOUTH),("daycare_rescue_point",ARRIVAL,DAYCARE),
                     ("toward_musical",DAYCARE,MUSICAL),("park",MUSICAL,PARK),("gym_facade",PARK,GYM),
                     ("route5_inert_approach",GYM,WEST_STOP)):
        length=tile_path(world,tiles,a,b)
        require(length and length==tile_path(world,tiles,b,a),"Nimbasa approach not reversible: "+name)
        paths[name]=length
    if detached is not None:
        detached["nimbasa"]=asset
    return {"dimensions":[W,H],"cells_checked":W*H,"proposed_paths":paths,
            "route_04_north_only_hypothetical":True,"route_05_open":False,"events":0,
            "maps_mounted":0,"new_ids":0,"native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN05_NIMBASA_KANTO_PARK_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
