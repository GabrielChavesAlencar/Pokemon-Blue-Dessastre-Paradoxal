"""Kanto-style bridge source geometry. Neither campaign endpoint is opened here."""
import json
from pathlib import Path
import sys

from source_inventory import loads, opening, require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders
from un04_nacrene_castelia_preflight import prove as registry
from un04_pinwheel_kanto_layout import SKYARROW_RESERVED,probe as forest
from un04_route3_kanto_source import data_patch

W,H=52,20
WEST=(0,9)
WEST_IN=(1,9)
EAST_RESERVED=(51,9)
EAST_IN=(50,9)
FOREST_IN=(20,1)
LOOKOUT=(29,10)

def draw():
    s=opening.layout("Skyarrow | ponte Kanto autoral",W,H,WATER,exterior=True)
    fill(s,0,0,7,50,11,PATH)
    fill(s,0,1,5,9,6,GRASS)
    fill(s,0,43,12,50,14,GRASS)
    fill(s,1,2,7,49,7,FENCE)
    fill(s,1,2,11,49,11,FENCE)
    for x,y,t in ((7,5,TREE),(48,14,TREE),(3,6,ROCK),(45,13,ROCK),(6,6,FLOWERS),
                  (22,8,LAMP),(29,8,LAMP),(37,10,LAMP),(46,13,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*WEST,0)
    s["access"]=[WEST]
    s["landmarks"]=[WEST_IN,LOOKOUT,EAST_IN]
    return validate_scene(s)

def proof(archive):
    claims=registry()["reserved_read_only"]
    require([claims[k] for k in ("pinwheel","skyarrow","castelia")]==[4044,4065,4010],"wrong refs")
    donor,palette=source_cases(archive)
    tiles=[None,palette]
    art=donor["tiles"]
    tokens={0:0,GRASS:art["grass"]["tile"],PATH:art["path"]["tile"],WATER:art["water_barrier"]["tile"],
            TREE:art["tree_barrier"]["tile"],FENCE:art["fence_barrier"]["tile"],ROCK:art["rock_barrier"]["tile"],
            LAMP:art["trim_passable"]["tile"],FLOWERS:art["flower_passable"]["tile"]}
    requested={}
    require(forest(archive,detached=requested)["skyarrow_open"] is False,"Pinwheel north already active")
    inner=loads(requested["pinwheel_opened"])
    require(not native_walkable(inner,tiles,SKYARROW_RESERVED),"committed forest exits drifted")
    w,h=inner.attrs["@width"],inner.attrs["@height"]
    data_patch(inner,SKYARROW_RESERVED,tokens[PATH],0,width=w,height=h)
    require(tile_path(inner,tiles,FOREST_IN,SKYARROW_RESERVED)==1,"unsafe forest return selection")
    s=draw()
    raw=build_rxdata({**s,"tileset_id":1,"layers":[
        *[[tokens[v] for v in row] for row in s["layers"][:2]],[0]*(W*H)]},b"")
    world=loads(raw)
    require(not world.attrs["@events"] and not world.attrs["@encounter_list"] and borders(world,tiles)=={WEST},
            "Castelia side or another perimeter point opened")
    require(all(native_walkable(world,tiles,(x,y))==walkable(s,x,y) for x in range(W) for y in range(H)),
            "wrong bridge blocking profile")
    paths={}
    for desc,a,b in (("threshold",WEST_IN,WEST),("lookout",WEST_IN,LOOKOUT),("toward_castelia",WEST_IN,EAST_IN)):
        n=tile_path(world,tiles,a,b)
        require(n and n==tile_path(world,tiles,b,a),"unsafe route or return: "+desc)
        paths[desc]=n
    return {"dimensions":[W,H],"cells":W*H,"reversible_walks":paths,"pinwheel_attachment_only_hypothetical":True,
            "castelia_open":False,"existing_pinwheel_north_closed":True,
            "events":0,"mounts":0,"new_ids":0,"native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_SKYARROW_KANTO_BRIDGE_LAYOUT_SOURCE_ONLY",
          json.dumps(proof(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
