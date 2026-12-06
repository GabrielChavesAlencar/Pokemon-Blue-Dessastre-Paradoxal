"""Draft the two functional rooms of the Nacrene museum complex using pinned Kanto art."""
from collections import Counter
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
from generate_sinnoh_original_j10a import (COUNTER,FLOOR,FLOOR_ALT,LAMP,PLANT,RUG,SHELF,WALL,
                                          at,fill,validate_scene,walkable)
from un02_route2_passability import native_walkable, tile_path
from un03_kanto_corridor_draft import choose_id
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_striaton_dreamyard_passability import borders
from un04_nacrene_museum_palette import inspect

SLOT=18
MUSEUM_PIN="ecc61dafa3f5ba3cad06ed60d7729085d09ef3c3743c3cea9db948d8d3f98a81"
W=30
M_H=22
G_H=28
SOUTH=(15,21)
M_ARRIVAL=(15,20)
NORTH=(15,0)
M_GYM_RETURN=(15,1)
G_SOUTH=(15,27)
G_ARRIVAL=(15,26)
LECTERN=(15,15)
DESK=(9,15)
LENORA=(15,6)
ROLES={
    FLOOR:("floor",(179,154,114),False,.97),
    FLOOR_ALT:("floor_detail",(189,162,129),False,.96),
    RUG:("runner",(156,82,69),False,.88),
    WALL:("wall",(122,128,133),True,.45),
    SHELF:("display",(115,83,53),True,.25),
    COUNTER:("counter",(166,114,71),True,.25),
    PLANT:("fixed_display",(83,122,73),True,.25),
    LAMP:("inset",(190,172,115),False,.16),
}

def layouts():
    m=opening.layout("Nacrene | Museu Kanto autoral",W,M_H,FLOOR)
    fill(m,0,13,0,17,21,RUG)
    fill(m,0,3,13,11,17,FLOOR_ALT)
    fill(m,1,4,4,10,6,SHELF)
    fill(m,1,20,4,25,7,SHELF)
    fill(m,1,7,14,10,14,COUNTER)
    fill(m,1,19,12,23,13,COUNTER)
    for x,y,t in ((5,18,PLANT),(24,18,PLANT),(12,9,LAMP),(18,9,LAMP)):
        at(m,1,x,y,t)
    # The opening layout adds a second interior wall at y=1; only clear the return landing.
    for edge in (SOUTH,NORTH,M_GYM_RETURN):
        at(m,1,*edge,0)
    m["access"]=[SOUTH,NORTH]
    m["landmarks"]=[M_ARRIVAL,M_GYM_RETURN,DESK,LECTERN]

    g=opening.layout("Nacrene | Biblioteca e sala de Lenora Kanto",W,G_H,FLOOR)
    fill(g,0,13,5,17,27,RUG)
    fill(g,0,8,5,22,10,FLOOR_ALT)
    for x,y in ((4,19),(4,14),(19,19),(19,14),(5,8),(20,8)):
        fill(g,1,x,y,x+5,y+1,SHELF)
    fill(g,1,12,4,17,4,COUNTER)
    for x,y,t in ((3,24,PLANT),(26,24,PLANT),(13,12,LAMP),(17,12,LAMP)):
        at(g,1,x,y,t)
    at(g,1,*G_SOUTH,0)
    g["access"]=[G_SOUTH]
    g["landmarks"]=[G_ARRIVAL,LENORA,(12,16),(18,20)]
    return {"museum":validate_scene(m),"gym_library":validate_scene(g)}

def probe(archive):
    inv=inspect(archive)
    binding=inv["palettes"][str(SLOT)]
    require(binding["sha256"]==MUSEUM_PIN and binding["size"]==[256,736] and
            any(x["donor_id_only"]==29 and x["pewter_link_in_index"] for x in binding["source_maps"]),
            "not the pinned Pewter Museum art")
    def member(path,limit):
        raw=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+path],stderr=subprocess.PIPE,timeout=30)
        require(0<len(raw)<=limit,"missing or oversized "+path)
        return raw
    data=member("Data/Tilesets.rxdata",150000)
    image_bytes=member("Graphics/Tilesets/Museum interior.png",2_000_000)
    require(sha256(data).hexdigest()==TILESET_TABLE_SHA and sha256(image_bytes).hexdigest()==MUSEUM_PIN,
            "palette source drift")
    tables=loads(data)
    tile=tables[SLOT]
    passes=passability_table(tile.attrs["@passages"])
    priors=passability_table(tile.attrs["@priorities"])
    museum=loads(member("Data/Map029.rxdata",800000))
    require(museum.attrs["@tileset_id"]==SLOT,"original museum has wrong palette index")
    cells=museum.attrs["@data"].data
    observed=Counter(struct.unpack_from("<"+"H"*((len(cells)-20)//2),cells,20))
    art=Image.open(BytesIO(image_bytes)).convert("RGBA")
    usable={tile_id:observed[tile_id] for tile_id in range(384,384+(art.width//32)*(art.height//32))
            if tile_id<min(len(passes),len(priors)) and priors[tile_id]==0}
    tokens={0:0}
    visuals={}
    for key,role in ROLES.items():
        tokens[key],visuals[role[0]]=choose_id(art,passes,priors,usable,key,role,set(tokens.values()))
    facts={}
    for name,draft in layouts().items():
        w,h=draft["width"],draft["height"]
        compiled=loads(build_rxdata({**draft,"tileset_id":SLOT,"layers":[
            *[[tokens[n] for n in layer] for layer in draft["layers"][:2]],[0]*(w*h)]},image_bytes))
        require(not compiled.attrs["@events"] and not compiled.attrs["@encounter_list"],"events entered a source draft")
        require(borders(compiled,tables)==set(draft["access"]),"wrong proposed thresholds")
        require(all(native_walkable(compiled,tables,(x,y))==walkable(draft,x,y)
                    for x in range(w) for y in range(h)),"tiles override expected floor mask")
        landing=M_ARRIVAL if name=="museum" else G_ARRIVAL
        targets=[*draft["access"],*draft["landmarks"][1:]]
        paths={}
        for target in targets:
            distance=tile_path(compiled,tables,landing,target)
            require(distance and distance==tile_path(compiled,tables,target,landing),"failed reversible interior route")
            paths[str(target)]=distance
        require(paths[str(SOUTH if name=="museum" else G_SOUTH)]==1,"unsafe return landing")
        if name=="museum":
            require(tile_path(compiled,tables,M_GYM_RETURN,NORTH)==1,"unsafe museum return from gym")
        facts[name]={"dimensions":[w,h],"checked_cells":w*h,"planned_paths":paths}
    return {"rooms":facts,"tiles":visuals,"events":0,"mounted_maps":0,"new_map_ids":0,
            "bookshelf_puzzle_implemented":False,"native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_NACRENE_KANTO_MUSEUM_GYM_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
