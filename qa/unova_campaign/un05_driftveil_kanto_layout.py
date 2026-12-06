"""Draft three connected BW1 references using pinned Kanto tiles, without mounting."""
from pathlib import Path
import json
import sys

from source_inventory import loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders
from un05_nimbasa_driftveil_preflight import probe as refs

R_E=(39,13)
R_W=(0,13)
B_E=(43,7)
B_W=(0,7)
D_E=(41,14)
BARRIER=(22,7)

def route5():
    s=opening.layout("Rota 5 | autoral Kanto",40,26,GRASS,exterior=True)
    fill(s,0,2,12,39,14,PATH)
    fill(s,0,12,8,21,15,PATH)
    fill(s,1,5,4,9,9,TREE)
    fill(s,1,25,18,33,21,TREE)
    fill(s,1,26,6,30,8,FENCE)
    fill(s,0,4,18,10,22,WATER)
    for x,y,t in ((20,18,ROCK),(15,7,FLOWERS),(24,12,LAMP),(30,16,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*R_E,0)
    s["access"]=[R_E]
    s["landmarks"]=[(38,13),(30,13),(16,12),(2,13)]
    return validate_scene(s)

def bridge(lowered):
    s=opening.layout("Driftveil Drawbridge | autoral Kanto",44,18,WATER,exterior=True)
    fill(s,0,1,7,43,7,PATH)
    fill(s,0,31,8,42,9,GRASS)
    fill(s,0,2,6,12,6,GRASS)
    fill(s,1,4,6,40,6,FENCE)
    fill(s,1,3,8,38,8,FENCE)
    fill(s,1,34,10,39,12,TREE)
    for x,y,t in ((4,5,ROCK),(6,5,LAMP),(35,9,FLOWERS)):
        at(s,0 if t in (ROCK,LAMP,FLOWERS) else 1,x,y,GRASS)
        at(s,1,x,y,t)
    if not lowered:
        at(s,1,*BARRIER,FENCE)
    at(s,1,*B_E,0)
    s["access"]=[B_E]
    s["landmarks"]=[(42,7),(23,7)]+([(1,7)] if lowered else [])
    return validate_scene(s)

def city():
    s=opening.layout("Driftveil | autoral Kanto",42,32,GRASS,exterior=True)
    fill(s,0,3,13,41,15,PATH)
    fill(s,0,12,14,16,28,PATH)
    fill(s,0,24,8,32,15,PATH)
    fill(s,0,29,21,38,27,WATER)
    fill(s,1,6,7,11,10,ROCK)
    fill(s,1,27,4,32,7,ROCK)
    fill(s,1,17,21,24,24,TREE)
    fill(s,1,5,20,9,23,FENCE)
    for x,y,t in ((10,13,LAMP),(18,13,FLOWERS),(14,29,ROCK),(21,27,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*D_E,0)
    s["access"]=[D_E]
    s["landmarks"]=[(40,14),(24,14),(29,9),(14,27)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    reserved=refs()["references"]
    require([reserved[x] for x in ("route_05","driftveil_drawbridge","driftveil_city","cold_storage","driftveil_gym")]==
        [4050,4020,4019,4015,4021],"wrong protected UN05 endpoints")
    evidence,palette=source_cases(archive)
    tiles=[None,palette]
    c=evidence["tiles"]
    mapping={0:0,GRASS:c["grass"]["tile"],PATH:c["path"]["tile"],WATER:c["water_barrier"]["tile"],
             TREE:c["tree_barrier"]["tile"],FENCE:c["fence_barrier"]["tile"],ROCK:c["rock_barrier"]["tile"],
             LAMP:c["trim_passable"]["tile"],FLOWERS:c["flower_passable"]["tile"]}
    worlds={}
    for label,s,entry in (("route5",route5(),R_E),("bridge_raised",bridge(False),B_E),
                          ("bridge_lowered",bridge(True),B_E),("driftveil",city(),D_E)):
        w,h=s["width"],s["height"]
        raw=build_rxdata({**s,"tileset_id":1,"layers":[
            *[[mapping[n] for n in layer] for layer in s["layers"][:2]],[0]*(w*h)]},b"")
        obj=loads(raw)
        require(borders(obj,tiles)=={entry} and not obj.attrs["@events"] and not obj.attrs["@encounter_list"],
                "an unproved event or border is open: "+label)
        require(all(native_walkable(obj,tiles,(x,y))==walkable(s,x,y) for x in range(w) for y in range(h)),
                "wrong donor collision: "+label)
        worlds[label]=obj
        if detached is not None:
            detached[label]=raw
    raised=worlds["bridge_raised"]
    lowered=worlds["bridge_lowered"]
    diff=[(x,y) for x in range(44) for y in range(18)
          if native_walkable(raised,tiles,(x,y))!=native_walkable(lowered,tiles,(x,y))]
    require(diff==[BARRIER],"more than the lift threshold changed")
    require(tile_path(raised,tiles,(42,7),(1,7))is None,"raised bridge can be walked across")
    h={}
    for label,a,b in (
        ("route5",(38,13),(2,13)),("bridge_lowered",(42,7),(1,7)),("driftveil",(40,14),(14,27))
    ):
        obj=worlds[label]
        n=tile_path(obj,tiles,a,b)
        require(n and n==tile_path(obj,tiles,b,a),"unsafe traversal: "+label)
        h[label]=n
    require(not native_walkable(worlds["route5"],tiles,R_W) and not native_walkable(lowered,tiles,B_W),
            "unproved approaches opened")
    return {"blueprints":4,"cells_checked":40*26+2*44*18+42*32,"walks":h,"lift_threshold":BARRIER,
            "route5_west_open":False,"bridge_west_open":False,"cold_storage_open":False,
            "maps_mounted":0,"events":0,"new_map_ids":0,"native_tested":False,"published":False}
if __name__=="__main__":
    print("UNOVA_UN05_ROUTE5_DRAWBRIDGE_DRIFTVEIL_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
