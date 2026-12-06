"""Authored Twist Mountain normal/snow routes and Icirrus; no season hooks or doors."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
from source_inventory import ROOT,loads,opening,require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from generate_sinnoh_original_j10a import FLOOR,FLOOR_ALT,WALL,FENCE,FLOWERS,GRASS,LAMP,PATH,ROCK,TREE,WATER,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import choose_id,source_cases
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_striaton_dreamyard_passability import borders
from un06_chargestone_gallery_layout import CAVES

TW,TH=46,30
TW_SOUTH=(20,29)
TW_START=(20,28)
TW_EAST=(45,8)
TW_FAR=(44,8)
IC_SOUTH=(20,33)

def city():
    s=opening.layout("Icirrus | áreas úmidas Kanto",44,34,GRASS,exterior=True)
    fill(s,0,18,9,22,33,PATH)
    fill(s,0,7,14,40,16,PATH)
    fill(s,0,20,5,23,16,PATH)
    fill(s,0,4,21,14,28,WATER)
    fill(s,0,26,19,38,26,WATER)
    fill(s,1,6,6,12,10,ROCK)
    fill(s,1,30,4,38,7,TREE)
    fill(s,1,23,25,25,30,FENCE)
    for x,y,t in ((21,8,LAMP),(14,16,FLOWERS),(18,24,LAMP),(9,18,FLOWERS)):
        at(s,1,x,y,t)
    at(s,1,*IC_SOUTH,0)
    s["access"]=[IC_SOUTH]
    s["landmarks"]=[(20,32),(22,6),(41,15),(20,1)]
    return validate_scene(s)

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for slug,mid in (("twist_mountain",4069),("icirrus_city",4024),("icirrus_gym",4025),("route_08",4053),("dragonspiral_tower",4017)):
        entry=maps["unova:bw:"+slug]
        require((entry["owner"],entry["id"],entry["state"])==("unova",mid,"reserved"),"late UN06 reservation changed")
    outdoor,palette=source_cases(archive)
    def member(n,limit):
        b=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+n],stderr=subprocess.PIPE,timeout=30)
        require(0<len(b)<=limit,"bad cave asset size")
        return b
    tile_data=member("Data/Tilesets.rxdata",150000)
    png=member("Graphics/Tilesets/Caves.png",4_000_000)
    require(sha256(tile_data).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==CAVES,"Kanto Cave source changed")
    data=loads(tile_data)
    p=data[6]
    passages,priors,tags=(passability_table(p.attrs[k]) for k in ("@passages","@priorities","@terrain_tags"))
    art=Image.open(BytesIO(png)).convert("RGBA")
    n={i:0 for i in range(384,min(len(passages),len(priors),len(tags))) if priors[i]==0 and tags[i]==0}
    ids={}
    for key,color,solid in ((FLOOR,(116,109,122),False),(FLOOR_ALT,(169,183,189),False),(WALL,(89,87,95),True)):
        ids[key],_=choose_id(art,passages,priors,n,key,("neutral Kanto",color,solid,.55),set(ids.values()))
    distances={}
    for label,gap in (("normal",33),("snow",8)):
        coords=[(x,y) for y in range(TH) for x in range(TW)]
        def accessible(x,y):
            return ((x,y)==TW_SOUTH or 1<=x<=TW-2 and 1<=y<=TH-2) and (y!=16 or x==gap)
        raw=build_rxdata({"width":TW,"height":TH,"tileset_id":6,"layers":[
            [ids[FLOOR_ALT] if label=="snow" and 14<=y<=18 else ids[FLOOR] for x,y in coords],
            [0 if accessible(x,y) else ids[WALL] for x,y in coords],[0]*(TW*TH)]},b"")
        w=loads(raw)
        require(borders(w,data)=={TW_SOUTH} and not w.attrs["@events"] and not w.attrs["@encounter_list"],"Twist exits active")
        require(all(native_walkable(w,data,q)==accessible(*q) for q in coords) and not native_walkable(w,data,TW_EAST),
            "wrong Twist collision or an open eastern exit")
        steps=tile_path(w,data,TW_START,TW_FAR)
        require(steps and steps==tile_path(w,data,TW_FAR,TW_START),"unsafe mountain return")
        distances[label]=steps
        if detached is not None:
            detached["twist_"+label]=raw
    require(distances["snow"]>distances["normal"],"snow variant doesn't detour")
    stock=[None,palette]
    a=outdoor["tiles"]
    mapping={0:0,GRASS:a["grass"]["tile"],PATH:a["path"]["tile"],WATER:a["water_barrier"]["tile"],
        TREE:a["tree_barrier"]["tile"],FENCE:a["fence_barrier"]["tile"],ROCK:a["rock_barrier"]["tile"],
        LAMP:a["trim_passable"]["tile"],FLOWERS:a["flower_passable"]["tile"]}
    c=city()
    w,h=c["width"],c["height"]
    raw=build_rxdata({**c,"tileset_id":1,"layers":[
        *[[mapping[t] for t in row] for row in c["layers"][:2]],[0]*(w*h)]},b"")
    town=loads(raw)
    require(borders(town,stock)=={IC_SOUTH} and not town.attrs["@events"] and not town.attrs["@encounter_list"],
            "Icirrus has an unproved exit or event")
    require(all(native_walkable(town,stock,(x,y))==walkable(c,x,y) for y in range(h) for x in range(w)),
            "Icirrus source collision mismatch")
    start,*goals=c["landmarks"]
    reach=[tile_path(town,stock,start,p) for p in goals]
    require(all(n and n==tile_path(town,stock,q,start) for n,q in zip(reach,goals)),"Icirrus turn-back blocked")
    if detached is not None:
        detached["icirrus"]=raw
    return {"twist_reservation":4069,"icirrus_reservation":4024,"icirrus_gym_reserved":4025,
        "twist_south_to_east_draft_steps":distances,"icirrus_walk_paths":reach,"icirrus_cells":w*h,
        "season_change_installed":False,"routes_installed":False,"engine_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN06_TWIST_MOUNTAIN_ICIRRUS_KANTO_LAYOUT_SOURCE_ONLY",
        json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
