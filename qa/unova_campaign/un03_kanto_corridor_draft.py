"""Draft a Kanto-colored UN03 corridor in memory; not a visual or native approval."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess

from PIL import Image
from source_inventory import loads, require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,PLANT,ROCK,TREE,WALL,WATER,WINDOW,walkable
from un02_route2_draft import NORTH_CLOSED_EDGE, route_drawing
from un02_route2_passability import native_walkable,tile_path
from un03_striaton_dreamyard_preview import CITY_E,CITY_E_IN,CITY_S,CITY_S_IN,YARD_W,YARD_W_IN,YARD_STOP,dreamyard,striaton
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA,main as validate_archive

OUTSIDE_SHA="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
# RGB targets rank source swatches for a provisional draft only. Match looks require
# checking in context and collision requires a separate, real Game.exe proof.
ROLES={
    GRASS:("grass",(114,152,65),False,0.96),
    PATH:("path",(192,162,103),False,0.96),
    WATER:("water_barrier",(68,130,187),True,0.96),
    TREE:("tree_barrier",(63,112,48),True,0.30),
    WALL:("wall_barrier",(170,152,122),True,0.87),
    FENCE:("fence_barrier",(129,92,63),True,0.25),
    ROCK:("rock_barrier",(115,116,110),True,0.25),
    PLANT:("plant_barrier",(96,138,63),True,0.25),
    FLOWERS:("flower_passable",(205,151,107),False,0.15),
    LAMP:("trim_passable",(222,199,123),False,0.15),
    WINDOW:("decorative_window",(130,162,176),None,0.20),
}

def choose_id(art,passes,priors,used,token,role,used_for_roles):
    _,rgb,blocked,coverage=role
    candidates=[]
    for id in sorted(used):
        if not 384<=id<min(len(passes),len(priors)) or id in used_for_roles:
            continue
        n=id-384; x,y=(n%8)*32,(n//8)*32
        if y+32>art.height:
            continue
        if blocked is not None and passes[id]&15!=(15 if blocked else 0):
            continue
        if not blocked and priors[id]!=0:
            continue
        pixels=[(r,g,b) for r,g,b,a in art.crop((x,y,x+32,y+32)).getdata() if a>=200]
        if len(pixels)<coverage*1024:
            continue
        if token in (GRASS,PATH,WATER) and priors[id]!=0:
            continue
        avg=tuple(sum(c)/len(c) for c in zip(*pixels))
        d=sum((c-v)**2 for c,v in zip(avg,rgb))
        candidates.append((d,-used[id],id,[round(a) for a in avg]))
    require(candidates,"no visible compatible FRLG tile for "+role[0])
    distance,uses,id,avg=min(candidates)
    return id,{"tile":id,"directions":passes[id]&15,"priority":priors[id],"rgb":avg,"observed_uses":-uses}

def build_cases(table,art_bytes,donors,*,detached_output=None):
    art=Image.open(BytesIO(art_bytes)).convert("RGBA")
    original=table[1]
    require(original.attrs["@tileset_name"] in ("Outside",b"Outside"),"unexpected outdoor tile table")
    require(art.size==(256,16064),"outside dimensions drifted")
    passes=passability_table(original.attrs["@passages"])
    priors=passability_table(original.attrs["@priorities"])
    used=Counter()
    for source in donors:
        require(source.attrs["@tileset_id"]==1,"wrong source exterior binding")
        data=source.attrs["@data"].data
        require((len(data)-20)%2==0,"source table framing changed")
        used.update(struct.unpack_from("<"+str((len(data)-20)//2)+"H",data,20))
    scenes={"striaton":striaton(),"dreamyard":dreamyard()}
    flattened={n:([scene["layers"][0],scene["layers"][1],
                 [0]*(scene["width"]*scene["height"])],scene) for n,scene in scenes.items()}
    mapping={0:0}; evidence={}
    for token in (GRASS,PATH,WATER,TREE,WALL,FENCE,ROCK,PLANT,FLOWERS,LAMP):
        id,record=choose_id(art,passes,priors,used,token,ROLES[token],set(mapping.values()))
        mapping[token]=id;evidence[ROLES[token][0]]=record
    # Upper overlay is deliberately omitted for the first collision specimen;
    # motifs from priorities on that third layer need their own subsequent proof.
    pairs={"striaton":(CITY_S_IN,CITY_E_IN,{CITY_S,CITY_E}),"dreamyard":(YARD_W_IN,YARD_STOP,{YARD_W})}
    result={}
    for name,(layers,scene) in flattened.items():
        w,h=scene["width"],scene["height"]
        require(all(val in mapping for layer in layers for val in layer),"unmapped terrain")
        raw=build_rxdata({**scene,"tileset_id":1,"layers":[[mapping[v] for v in layer] for layer in layers]},art_bytes)
        world=loads(raw)
        require(not world.attrs["@events"] and not world.attrs["@encounter_list"],"candidate events must be absent")
        coords=[(x,y) for y in range(h) for x in range(w)]
        require(all(native_walkable(world,table,pt)==walkable(scene,*pt) for pt in coords),
                "Kanto palette changes original walkability: "+name)
        a,b,ports=pairs[name]
        measured={pt for pt in coords if (pt[0] in (0,w-1) or pt[1] in (0,h-1)) and native_walkable(world,table,pt)}
        require(measured==ports,"unexpected open map perimeter: "+name)
        forward=tile_path(world,table,a,b);back=tile_path(world,table,b,a)
        require(forward==back and forward is not None and forward>=15,"broken path or return: "+name)
        if detached_output is not None:
            detached_output[name]=(raw,[walkable(scene,*pt) for pt in coords],a,b,measured,forward)
        result[name]={"size":[w,h],"boundary":[list(pt) for pt in sorted(ports)],
                      "forward_steps":forward,"return_steps":back,"cells_matching":len(coords)}
    require(not walkable(route_drawing(),*NORTH_CLOSED_EDGE),"real Route 2 north must stay closed")
    return {"results":result,"tiles":evidence,"selected_from_outside_sha256":OUTSIDE_SHA,
            "visual_approval":False,"engine_tested":False,"published":False,"map_ids_allocated":0,
            "new_doors_activated":0,"mounted_events":0,"archive_images_emitted":0}

def source_cases(archive,*,detached_output=None):
    validate_archive(archive)
    def member(path,limit):
        raw=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+path],stderr=subprocess.PIPE,timeout=35)
        require(0<len(raw)<=limit,"missing/oversized member "+path)
        return raw
    table=member("Data/Tilesets.rxdata",150000)
    png=member("Graphics/Tilesets/Outside.png",4_000_000)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==OUTSIDE_SHA,
            "outdoor source identity drift")
    donor=[loads(member(f"Data/Map{n:03d}.rxdata",550000)) for n in (5,24,25)]
    tiles=loads(table)
    return build_cases(tiles,png,donor,detached_output=detached_output),tiles[1]

if __name__=="__main__":
    import sys
    report,_=source_cases(Path(sys.argv[1]).resolve(strict=True))
    print("UNOVA_UN03_KANTO_CORRIDOR_REMAP_SOURCE_ONLY",json.dumps(report,sort_keys=True))
