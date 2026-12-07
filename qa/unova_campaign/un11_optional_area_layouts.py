"""Draft unused authored Kanto-colored scenes for White BW1 optional content, no active NPCs."""
from io import BytesIO
import json
import sys
from pathlib import Path
from hashlib import sha256
import subprocess

from PIL import Image
from source_inventory import ROOT, loads, require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_striaton_dreamyard_passability import borders
from un03_kanto_corridor_draft import source_cases, choose_id
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un05_cold_storage_layout import CAVES
from compile_sinnoh_playable_j04 import passability_table

SITES={"mistralton_cave":4031,"giant_chasm":4023,"abundant_shrine":4007,
       "battle_subway":4009,"royal_unova":4064}
SHAPES={"mistralton_cave":(43,32),"giant_chasm":(51,41),"abundant_shrine":(44,34),
        "battle_subway":(37,28),"royal_unova":(41,25)}
ANCHORS={"mistralton_cave":((7,22),(35,18)),"giant_chasm":((25,37),(25,8)),
         "abundant_shrine":((7,22),(35,12)),"battle_subway":((18,25),(18,6)),"royal_unova":((20,22),(20,5))}

def two_regions(archive):
    outside,palette=source_cases(archive)
    ext={k:v["tile"] for k,v in outside["tiles"].items()}
    def member(name):
        return subprocess.check_output(["7z","x","-so",str(archive),PREFIX+name],stderr=subprocess.PIPE,timeout=30)
    tb=member("Data/Tilesets.rxdata")
    img=member("Graphics/Tilesets/Caves.png")
    require(sha256(tb).hexdigest()==TILESET_TABLE_SHA and sha256(img).hexdigest()==CAVES,"wrong Kanto cave asset")
    cave=loads(tb)[6]
    art=Image.open(BytesIO(img)).convert("RGBA")
    fs=passability_table(cave.attrs["@passages"])
    ps=passability_table(cave.attrs["@priorities"])
    tags=passability_table(cave.attrs["@terrain_tags"])
    pool={i:0 for i in range(384,min(len(fs),len(ps),len(tags))) if not ps[i] and not tags[i]}
    data={}
    for k,rgb,blocked,cover in (("dry",(114,111,117),False,.91),
                                  ("barrier",(62,58,72),True,.4),("trim",(187,170,137),False,.2)):
        data[k]=choose_id(art,fs,ps,pool,0,(k,rgb,blocked,cover),set(data.values()))[0]
    return (ext,palette),(data,cave)

def build(name,outside,cave):
    w,h=SHAPES[name]
    inside=name in ("mistralton_cave","battle_subway")
    art,palette=cave if inside else outside
    floor=art["dry"] if inside else art["grass"]
    solid=art["barrier"] if inside else art["fence_barrier"]
    charm=art["trim"] if inside else art["trim_passable"]
    b=[floor]*(w*h)
    v=[0]*(w*h)
    up=[0]*(w*h)
    def rect(layer,t,x0,x1,y0,y1):
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                layer[y*w+x]=t
    if name=="giant_chasm":
        rect(v,art["rock_barrier"],5,16,5,18)
        rect(v,art["tree_barrier"],34,45,6,27)
        rect(b,art["path"],23,27,7,37)
        rect(v,charm,21,29,6,6)
    elif name=="abundant_shrine":
        rect(v,art["tree_barrier"],20,25,1,h-2)
        # This closed band represents the still-unmounted water-course branch. Do not claim Surf.
        rect(v,art["rock_barrier"],31,39,6,8)
        rect(b,art["path"],32,38,10,16)
    elif name=="mistralton_cave":
        # Unmounted central gate shelf; native Surf will need a correctly tagged stock pool.
        rect(v,solid,17,22,1,h-2)
        rect(v,charm,33,37,16,16)
    elif name=="battle_subway":
        rect(v,solid,3,10,5,10)
        rect(v,solid,26,33,5,10)
        rect(v,charm,13,23,7,8)
    elif name=="royal_unova":
        rect(b,art["path"],6,34,3,22)
        rect(v,solid,4,7,7,18)
        rect(v,solid,33,36,7,18)
        rect(v,charm,14,26,4,4)
    rect(v,solid,0,w-1,0,0);rect(v,solid,0,w-1,h-1,h-1)
    rect(v,solid,0,0,0,h-1);rect(v,solid,w-1,w-1,0,h-1)
    raw=build_rxdata({"width":w,"height":h,"tileset_id":1,"layers":[b,v,up]},b"")
    world=loads(raw)
    tiles=[None,palette]
    a,z=ANCHORS[name]
    dist=tile_path(world,tiles,a,z)
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "unexpected active optional map edge or NPC")
    require(native_walkable(world,tiles,a) and native_walkable(world,tiles,z),"isolated active point would not be walkable")
    blocked=name in ("abundant_shrine","mistralton_cave")
    require((dist is None) if blocked else (dist and dist==tile_path(world,tiles,z,a)),
            "unexpected gated access or round trip")
    return raw,{"id":SITES[name],"len":w*h,"candidate_anchor":z,"entry":a,"separate_walk_islands":blocked,
                "dry_steps":dist,"native_tested":False}

def probe(archive):
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for name,num in SITES.items():
        v=registry["unova:bw:"+name]
        require((v["owner"],v["state"],v["id"])==("unova","reserved",num),"wrong optional area reference")
    tiles=two_regions(archive)
    return {name:build(name,*tiles)[1] for name in SITES}

if __name__=="__main__":
    print("UNOVA_UN11_OPTIONAL_AREAS_KANTO_LINKS_SOURCE_ONLY",json.dumps({
        "sources":probe(Path(sys.argv[1]).resolve(strict=True)),"native_tested":False,
        "released":False,"encounters":0,"ferries_or_subway_started":False},sort_keys=True))
