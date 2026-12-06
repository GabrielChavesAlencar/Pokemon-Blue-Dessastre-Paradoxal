"""Cold Storage authored using Kanto Seafoam source tiles. Sliding is only simulated here."""
from collections import deque
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
from source_inventory import loads, opening, require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from generate_sinnoh_original_j10a import (COUNTER,FLOOR,FLOOR_ALT,LAMP,ROCK,RUG,SHELF,WALL,
                                          at,fill,validate_scene,walkable)
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import choose_id
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_striaton_dreamyard_passability import borders
from un05_cold_storage_palette import inspect

W,H=34,29
SOUTH=(17,28)
ARRIVAL=(17,27)
BEFORE_ICE=(9,24)
ICE_JUNCTION=(9,8)
AFTER_ICE=(24,8)
CONTAINER=(24,4)
ICE_TAG=12
CAVES="0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
ROLES={
    FLOOR:("floor",(166,154,141),False,.96),
    RUG:("dry_staging_strip",(189,170,122),False,.96),
    WALL:("perimeter",(104,112,115),True,.52),
    SHELF:("cargo",(130,102,84),True,.38),
    COUNTER:("container",(98,116,125),True,.36),
    ROCK:("crate",(112,91,76),True,.3),
    LAMP:("low_light",(169,164,128),False,.20),
}
def drawing():
    s=opening.layout("Cold Storage | rascunho Kanto",W,H,FLOOR)
    fill(s,0,12,25,21,27,RUG)
    fill(s,0,9,9,9,23,FLOOR_ALT)
    fill(s,0,10,8,23,8,FLOOR_ALT)
    fill(s,1,1,16,W-2,16,WALL)
    at(s,1,9,16,0)
    fill(s,1,12,7,23,7,WALL)
    fill(s,1,12,9,23,9,WALL)
    fill(s,1,3,11,7,13,SHELF)
    fill(s,1,17,12,26,14,SHELF)
    fill(s,1,3,18,6,22,COUNTER)
    fill(s,1,14,18,20,21,COUNTER)
    fill(s,1,21,3,26,3,COUNTER)
    for x,y,t in ((5,24,ROCK),(21,23,LAMP),(25,21,ROCK),(24,5,LAMP)):
        at(s,1,x,y,t)
    at(s,1,*SOUTH,0)
    s["access"]=[SOUTH]
    s["landmarks"]=[ARRIVAL,BEFORE_ICE,ICE_JUNCTION,AFTER_ICE,CONTAINER]
    return validate_scene(s)

def probe(archive,*,detached=None):
    seen=inspect(archive)
    proof=seen["palettes"]["6"]
    require(seen["cold_storage_reference"]==4015 and proof["sha256"]==CAVES and
        any(row["kanto_link_in_index"] and "Seafoam" in row["label"] for row in proof["source_maps"]),
        "wrong Seafoam source")
    def member(path,limit):
        b=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+path],stderr=subprocess.PIPE,timeout=30)
        require(0<len(b)<=limit,"wrong archive member size")
        return b
    table=member("Data/Tilesets.rxdata",150000)
    png=member("Graphics/Tilesets/Caves.png",4_000_000)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==CAVES,"asset drift")
    tiles=loads(table)
    palette=tiles[6]
    passages=passability_table(palette.attrs["@passages"])
    priors=passability_table(palette.attrs["@priorities"])
    terrain=passability_table(palette.attrs["@terrain_tags"])
    img=Image.open(BytesIO(png)).convert("RGBA")
    possible={n:0 for n in range(384,min(len(passages),len(priors),len(terrain))) if priors[n]==0}
    native_ice={n:c for n,c in possible.items() if terrain[n]==ICE_TAG}
    # Reserve the tagged ice tile before assigning visual floor/walls.
    ice_role=("ice",(169,204,212),False,.85)
    try:
        ice,ice_art=choose_id(img,passages,priors,native_ice,FLOOR_ALT,ice_role,set())
    except ValueError:
        ice,ice_art=choose_id(img,passages,priors,possible,FLOOR_ALT,ice_role,set())
    mapping={0:0,FLOOR_ALT:ice}
    for tag,role in ROLES.items():
        mapping[tag],_=choose_id(img,passages,priors,possible,tag,role,set(mapping.values()))
    chosen_has_native_ice=terrain[ice]==ICE_TAG
    s=drawing()
    raw=build_rxdata({**s,"tileset_id":6,"layers":[
        *[[mapping[n] for n in row] for row in s["layers"][:2]],[0]*(W*H)]},png)
    world=loads(raw)
    require(borders(world,tiles)=={SOUTH} and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "unproved map opening")
    require(all(native_walkable(world,tiles,(x,y))==walkable(s,x,y) for y in range(H) for x in range(W)),
            "wrong warehouse collision")
    ice_points={(x,y) for y in range(H) for x in range(W) if s["layers"][0][x+y*W]==FLOOR_ALT}
    def simulate(start,delta):
        dx,dy=delta
        p=start
        length=0
        while True:
            nxt=(p[0]+dx,p[1]+dy)
            if not native_walkable(world,tiles,nxt):
                return p,length
            p=nxt
            length+=1
            if p not in ice_points:
                return p,length
    def dry_only(a,b):
        queue=deque([a])
        visited={a}
        while queue:
            x,y=queue.popleft()
            if (x,y)==b:
                return True
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                q=(x+dx,y+dy)
                if q not in ice_points and q not in visited and native_walkable(world,tiles,q):
                    visited.add(q)
                    queue.append(q)
        return False
    require(not dry_only(ARRIVAL,CONTAINER),"warehouse ice bypassed on dry ground")
    require(dry_only(ARRIVAL,BEFORE_ICE) and dry_only(AFTER_ICE,CONTAINER),"ice entry or safe bank blocked")
    trip=(simulate(BEFORE_ICE,(0,-1)),simulate(ICE_JUNCTION,(1,0)),
          simulate(AFTER_ICE,(-1,0)),simulate(ICE_JUNCTION,(0,1)))
    require([p for p,_ in trip]==[ICE_JUNCTION,AFTER_ICE,ICE_JUNCTION,BEFORE_ICE],
            "ice segment traps or exits at wrong point")
    if detached is not None:
        detached.update(cold_storage=raw,ice_tile=ice,ice_tag_is_stock=chosen_has_native_ice)
    return {"dimensions":[W,H],"cells_checked":W*H,"ice_cells":len(ice_points),
            "vertical_horizontal_and_reverse":trip,"cave_png_sha256":CAVES,"chosen_stock_terrain":terrain[ice],
            "chosen_already_tagged_ice":chosen_has_native_ice,"native_ice_movement_proved":False,
            "events":0,"maps_mounted":0,"new_map_ids":0,"published":False}
if __name__=="__main__":
    print("UNOVA_UN05_COLD_STORAGE_KANTO_SLIDE_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
