"""Kanto-sourced sandy Route 4 and an unmounted Castelia exit proposal."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
from source_inventory import loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from generate_sinnoh_original_j10a import FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import OUTSIDE_SHA,choose_id,source_cases
from un03_kanto_palette_inventory import PREFIX
from un03_striaton_dreamyard_passability import borders
from un04_castelia_kanto_layout import HIDEOUT_FRONT,E as CITY_E,draw as castelia,probe as castelia_proof
from un04_route3_kanto_source import data_patch
from un05_nimbasa_driftveil_preflight import probe as refs

W,H=42,40
SOUTH=(21,39)
SOUTH_IN=(21,38)
SOUTH_CHECKPOINT=(20,35)
CHEREN=(24,26)
NORTH=(21,0)
NORTH_STOP=(21,2)
WEST=(0,18)
DESERT_STOP=(2,18)
CITY_N=(22,0)
CITY_N_IN=(22,1)

def draw():
    s=opening.layout("Rota 4 | rascunho Kanto",W,H,GRASS,exterior=True)
    fill(s,0,19,2,24,39,PATH)
    fill(s,0,3,17,22,19,PATH)
    fill(s,0,21,22,28,29,PATH)
    fill(s,0,4,27,11,34,WATER)
    fill(s,1,6,6,12,12,ROCK)
    fill(s,1,6,20,10,24,TREE)
    fill(s,1,27,4,35,10,ROCK)
    fill(s,1,27,15,34,17,FENCE)
    fill(s,1,31,26,37,31,TREE)
    for x,y,t in ((16,13,ROCK),(14,17,FLOWERS),(24,31,LAMP),(18,34,LAMP),(30,22,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*SOUTH,0)
    s["access"]=[SOUTH]
    s["landmarks"]=[SOUTH_IN,SOUTH_CHECKPOINT,CHEREN,NORTH_STOP,DESERT_STOP]
    return validate_scene(s)

def probe(archive,*,detached=None):
    res=refs()["references"]
    require([res[k] for k in ("castelia_city","route_04","nimbasa_city","desert_resort")]==[4010,4049,4038,4016],
            "unexpected UN05 reservations")
    require(not castelia_proof(archive)["bridge_open"],"Castelia source setup must stay detached")
    art,palette=source_cases(archive)
    tiles=[None,palette]
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/Outside.png"],
                              stderr=subprocess.PIPE,timeout=35)
    require(sha256(png).hexdigest()==OUTSIDE_SHA,"not the pinned Kanto Outside sheet")
    image=Image.open(BytesIO(png)).convert("RGBA")
    passages=passability_table(palette.attrs["@passages"])
    priorities=passability_table(palette.attrs["@priorities"])
    usable=Counter({i:0 for i in range(384,min(len(passages),len(priorities))) if priorities[i]==0})
    choices=art["tiles"]
    existing={choices[key]["tile"] for key in choices}
    sand,sand_record=choose_id(image,passages,priorities,usable,GRASS,
                              ("sand",(211,180,121),False,.985),existing)
    trail,trail_record=choose_id(image,passages,priorities,usable,PATH,
                                ("sand_track",(185,146,106),False,.985),existing|{sand})
    tokens={0:0,GRASS:choices["grass"]["tile"],PATH:choices["path"]["tile"],WATER:choices["water_barrier"]["tile"],
            TREE:choices["tree_barrier"]["tile"],FENCE:choices["fence_barrier"]["tile"],ROCK:choices["rock_barrier"]["tile"],
            LAMP:choices["trim_passable"]["tile"],FLOWERS:choices["flower_passable"]["tile"]}
    def compile_map(s,mapping):
        w,h=s["width"],s["height"]
        return build_rxdata({**s,"tileset_id":1,"layers":[
            *[[mapping[t] for t in row] for row in s["layers"][:2]],[0]*(w*h)]},b"")
    city=castelia()
    base=loads(compile_map(city,tokens))
    require(borders(base,tiles)=={CITY_E} and not native_walkable(base,tiles,CITY_N),"existing Castelia north already open")
    data_patch(base,CITY_N,tokens[PATH],0,width=city["width"],height=city["height"])
    require(borders(base,tiles)=={CITY_E,CITY_N} and tile_path(base,tiles,CITY_N_IN,CITY_N)==1,
            "unsafe hypothetical Castelia return")
    scene=draw()
    packed=compile_map(scene,{**tokens,GRASS:sand,PATH:trail})
    world=loads(packed)
    require(borders(world,tiles)=={SOUTH} and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "northern Nimbasa or western desert exit opened early")
    require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for y in range(H) for x in range(W)),
            "source geometry mask differs")
    require(not any(native_walkable(world,tiles,x) for x in (NORTH,WEST)),"unproven destination opened")
    walks={}
    for name,a,b in (("return_threshold",SOUTH_IN,SOUTH),("south_checkpoint",SOUTH_IN,SOUTH_CHECKPOINT),
                     ("cheren_checkpoint",SOUTH_CHECKPOINT,CHEREN),("nimbasa_approach",CHEREN,NORTH_STOP),
                     ("desert_approach",CHEREN,DESERT_STOP)):
        n=tile_path(world,tiles,a,b)
        require(n and n==tile_path(world,tiles,b,a),"unreachable route waypoint: "+name)
        walks[name]=n
    if detached is not None:
        detached["route4"]=packed
    return {"dimensions":[W,H],"cells_checked":W*H,"walks":walks,"sand":{k:v for k,v in sand_record.items() if k!="observed_uses"},
            "sand_track":{k:v for k,v in trail_record.items() if k!="observed_uses"},
            "sand_palette_search":"whole pinned Kanto sheet, no donor-map frequency inferred",
            "castelia_proposal_only":True,"nimbasa_open":False,"desert_open":False,"mounted_maps":0,
            "event_count":0,"new_map_ids":0,"native_tested":False,"published":False}
if __name__=="__main__":
    print("UNOVA_UN05_ROUTE4_KANTO_SAND_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
