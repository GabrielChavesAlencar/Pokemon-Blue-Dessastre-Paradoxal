"""Relic Castle landings and separated fall targets, before any quicksand or scene."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
from source_inventory import ROOT,loads,require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from generate_sinnoh_original_j10a import FLOOR,FLOOR_ALT,WALL
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import choose_id
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA,main as validate_archive
from un03_striaton_dreamyard_passability import borders

W,H=78,60
PORCH=(8,59)
EXIT=(66,0)
TOWER_SLOT=6
TOWER_NAME="Caves.png"
from un06_chargestone_gallery_layout import CAVES as TOWER_SHA
FLOORS={
    "entrance":((4,43,17,58),(8,57),((8,58),(15,44))),
    "b1f":((22,40,36,55),(24,53),((34,42),(23,54))),
    "b2f":((43,41,59,56),(45,54),((57,43),(44,55))),
    "b3f":((55,22,73,36),(57,34),((71,24),(56,35))),
    "b4f":((34,18,50,32),(36,30),((48,20),(35,31))),
    "b5f":((18,2,33,15),(20,13),((30,4),(19,14))),
    "optional_b4_return":((4,18,20,32),(6,30),((18,20),(5,31))),
}
DEBRIS=({(x,49) for x in range(7,15)}|{(x,47) for x in range(25,33)}|
        {(x,32) for x in range(61,68)}|{(x,24) for x in range(37,46)}|
        {(x,27) for x in range(7,17)})

def probe(archive,*,detached=None):
    t=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]["unova:bw:relic_castle"]
    require((t["id"],t["owner"],t["state"])==(4046,"unova","reserved"),"Relic Castle reference changed")
    validate_archive(archive)
    def member(name,limit):
        b=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+name],stderr=subprocess.PIPE,timeout=30)
        require(0<len(b)<=limit,"unexpected archive member size")
        return b
    table,png=member("Data/Tilesets.rxdata",150_000),member("Graphics/Tilesets/"+TOWER_NAME,4_000_000)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==TOWER_SHA,"unexpected Kanto Caves atlas")
    tiles=loads(table)
    palette=tiles[TOWER_SLOT]
    art=Image.open(BytesIO(png)).convert("RGBA")
    p,prio,tags=(passability_table(palette.attrs[n]) for n in ("@passages","@priorities","@terrain_tags"))
    neutral={i:0 for i in range(384,min(len(p),len(prio),len(tags))) if prio[i]==0 and tags[i]==0}
    picked={0:0}
    for e,color,solid in ((FLOOR,(116,109,122),False),(FLOOR_ALT,(169,183,189),False),(WALL,(89,87,95),True)):
        picked[e],_=choose_id(art,p,prio,neutral,e,("Relic Castle neutral",color,solid,.40),set(picked.values()))
    def allowed(x,y):
        return (x,y) not in DEBRIS and any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in FLOORS.values())
    points=[(x,y) for y in range(H) for x in range(W)]
    landings={start for _,start,_ in FLOORS.values()}
    raw=build_rxdata({"width":W,"height":H,"tileset_id":TOWER_SLOT,"layers":[
        [picked[FLOOR_ALT] if p in landings else picked[FLOOR] for p in points],
        [0 if allowed(*p) else picked[WALL] for p in points],[0]*(W*H)]},b"")
    world=loads(raw)
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
        "Relic Castle draft unexpectedly active")
    require(all(native_walkable(world,tiles,p)==allowed(*p) for p in points),"Relic Castle collision mismatch")
    local={}
    for name,(_,landing,targets) in FLOORS.items():
        distances=[tile_path(world,tiles,landing,t) for t in targets]
        require(all(n and n==tile_path(world,tiles,t,landing) for n,t in zip(distances,targets)),"unsafe stairs approach")
        require(all(other==landing or tile_path(world,tiles,landing,other) is None for other in landings),"floor bypass")
        local[name]=distances
    if detached is not None:
        detached["relic_castle"]=raw
    return {"map_reference":4046,"cells_checked":W*H,"landing_walks":local,"stairs_installed":False,
        "porch_blocked":not native_walkable(world,tiles,PORCH),"story_installed":False,
        "bottom_scene_installed":False,"stone_awarded":False,"quicksand_installed":False,"engine_tested":False,
        "campaign_active":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_RELIC_CASTLE_KANTO_NEUTRAL_LAYOUT_SOURCE_ONLY",
        json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
