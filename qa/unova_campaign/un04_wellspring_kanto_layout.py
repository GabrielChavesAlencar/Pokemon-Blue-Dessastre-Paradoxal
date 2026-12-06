"""An authored Wellspring room and proposed Route 3 connection using pinned Kanto pixels."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys

from PIL import Image
from source_inventory import loads, opening, require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from generate_sinnoh_original_j10a import FLOOR,FENCE,FLOWERS,LAMP,PATH,ROCK,WALL,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import choose_id,source_cases as outdoors
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_striaton_dreamyard_passability import borders
from un04_route3_kanto_source import ROUTE_E,ROUTE_E_IN,ROUTE_N_RESERVED,data_patch,proof as route3
from un04_wellspring_palette_inventory import inspect as inventory

SLOT=6
CAVES_SHA="0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
W,H=32,24
ENTRANCE=(13,23)
LANDING=(13,22)
PLASMA_POINT=(22,8)
SIDE=(8,10)
ROUTE_N_IN=(12,1)
ROLES={
    FLOOR:("floor",(141,113,87),False,.96),
    PATH:("trail",(165,132,96),False,.96),
    WALL:("rock_wall",(100,92,104),True,.6),
    WATER:("water_barrier",(72,130,178),True,.85),
    ROCK:("boulder",(114,108,105),True,.25),
    FENCE:("ledge",(109,88,79),True,.3),
    FLOWERS:("detritus",(131,121,90),False,.25),
    LAMP:("highlight",(180,150,105),False,.20),
}


def cave():
    s=opening.layout("Wellspring | recinto autoral de QA",W,H,FLOOR)
    fill(s,0,11,15,16,23,PATH)
    fill(s,0,15,14,24,16,PATH)
    fill(s,0,21,7,24,15,PATH)
    fill(s,0,16,8,19,13,WATER)
    fill(s,1,4,5,9,7,WALL)
    fill(s,1,5,15,9,17,ROCK)
    fill(s,1,24,17,27,20,FENCE)
    for x,y,tile in ((10,18,LAMP),(11,10,FLOWERS),(24,12,ROCK),(26,7,LAMP),(8,13,ROCK)):
        at(s,1,x,y,tile)
    at(s,1,*ENTRANCE,0)
    s["access"]=[ENTRANCE]
    s["landmarks"]=[LANDING,PLASMA_POINT,SIDE]
    return validate_scene(s)


def prove(archive, *, detached=None):
    inv=inventory(archive)
    require(inv["palettes"][str(SLOT)]["sha256"]==CAVES_SHA and inv["wellspring_reference"]==4076,
            "cave palette binding drifted")
    def member(path,limit):
        raw=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+path],stderr=subprocess.PIPE,timeout=30)
        require(0<len(raw)<=limit,"source member out of bounds")
        return raw
    table=member("Data/Tilesets.rxdata",150000)
    png=member("Graphics/Tilesets/Caves.png",4000000)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==CAVES_SHA,
            "wrong cave source files")
    tiles=loads(table)
    src=tiles[SLOT]
    passages=passability_table(src.attrs["@passages"])
    priorities=passability_table(src.attrs["@priorities"])
    seen=Counter()
    for id in (36,37,38,82):
        donor=loads(member(f"Data/Map{id:03d}.rxdata",800000))
        require(donor.attrs["@tileset_id"]==SLOT,"non-cave donor")
        data=donor.attrs["@data"].data
        seen.update(struct.unpack_from(f"<{(len(data)-20)//2}H",data,20))
    image=Image.open(BytesIO(png)).convert("RGBA")
    require(image.size==(256,6368),"unexpected cave sheet dimensions")
    # Prefer priority zero for this first bounded collision proof; no upper art.
    usable=Counter({k:v for k,v in seen.items() if k<len(priorities) and priorities[k]==0})
    mapping={0:0}
    report={}
    for token,role in ROLES.items():
        mapping[token],report[role[0]]=choose_id(image,passages,priorities,usable,token,role,set(mapping.values()))
    draft=cave()
    require(all(n in mapping for row in draft["layers"][:2] for n in row),"unknown authored cave token")
    raw=build_rxdata({**draft,"tileset_id":SLOT,
                     "layers":[*[[mapping[n] for n in row] for row in draft["layers"][:2]],[0]*(W*H)]},png)
    world=loads(raw)
    require(not world.attrs["@events"] and not world.attrs["@encounter_list"] and borders(world,tiles)=={ENTRANCE},
            "Wellspring should have one proposed entrance only")
    require(all(native_walkable(world,tiles,(x,y))==walkable(draft,x,y) for x in range(W) for y in range(H)),
            "cave collision differs from the drawing")
    paths={}
    for name,target in (("plasma_point",PLASMA_POINT),("side_room",SIDE),("entry",ENTRANCE)):
        steps=tile_path(world,tiles,LANDING,target)
        require(steps and steps==tile_path(world,tiles,target,LANDING),"cave return impossible to "+name)
        paths[name]=steps
    before={}
    route3(archive,detached_output=before)
    outside,outdoor_tile=outdoors(archive)
    old=loads(before["route3"])
    require(borders(old,[None,outdoor_tile])=={ROUTE_E} and not native_walkable(old,[None,outdoor_tile],ROUTE_N_RESERVED),
            "northern Route 3 opened in baseline")
    proposed=deepcopy(old)
    data_patch(proposed,ROUTE_N_RESERVED,outside["tiles"]["path"]["tile"],0,width=40,height=30)
    require(borders(proposed,[None,outdoor_tile])=={ROUTE_E,ROUTE_N_RESERVED} and
            tile_path(proposed,[None,outdoor_tile],ROUTE_N_IN,ROUTE_N_RESERVED)==1,"bad northern seam or return")
    require(tile_path(proposed,[None,outdoor_tile],ROUTE_E_IN,ROUTE_N_IN)==
            tile_path(proposed,[None,outdoor_tile],ROUTE_N_IN,ROUTE_E_IN) is not None,"bad route3 approach")
    if detached is not None:
        detached["wellspring"]=raw
    return {"wellspring_dimensions":[W,H],"cells_checked":W*H,"routes_and_returns":paths,"tiles":report,
            "cave_entrance_and_landing":[ENTRANCE,LANDING],"proposed_north_seam":[ROUTE_N_RESERVED,ROUTE_N_IN],
            "historical_route3_north_closed":True,"game_maps_mounted":0,"events":0,"new_map_ids":0,
            "native_tested":False,"graphics_uploaded":0,"published":False}


if __name__=="__main__":
    print("UNOVA_UN04_WELLSPRING_KANTO_LAYOUT_SOURCE_ONLY",
          json.dumps(prove(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
