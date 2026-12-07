"""Neutral cave landings for Victory Road; no slopes, rival or installed gate."""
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

W,H=64,47
PORCH=(8,46)
EXIT=(55,0)
TOWER_SLOT=6
TOWER_NAME="Caves.png"
from un06_chargestone_gallery_layout import CAVES as TOWER_SHA
FLOORS={
    "approach":((4,31,18,45),(8,44),((8,45),(16,32))),
    "inside_west":((23,23,38,36),(25,34),((35,24),(24,35))),
    "inside_east":((44,12,59,27),(46,25),((57,13),(45,26))),
    "league_apron":((45,1,60,8),(47,7),((55,1),(46,8))),
}
DEBRIS=({(x,38) for x in range(7,15)}|{(x,29) for x in range(26,34)}|
        {(x,20) for x in range(47,54)})

def probe(archive,*,detached=None):
    t=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]["unova:bw:victory_road"]
    require((t["id"],t["owner"],t["state"])==(4074,"unova","reserved"),"Victory Road reference changed")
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
        picked[e],_=choose_id(art,p,prio,neutral,e,("Victory Road neutral",color,solid,.40),set(picked.values()))
    def allowed(x,y):
        return (x,y) not in DEBRIS and any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in FLOORS.values())
    points=[(x,y) for y in range(H) for x in range(W)]
    landings={start for _,start,_ in FLOORS.values()}
    raw=build_rxdata({"width":W,"height":H,"tileset_id":TOWER_SLOT,"layers":[
        [picked[FLOOR_ALT] if p in landings else picked[FLOOR] for p in points],
        [0 if allowed(*p) else picked[WALL] for p in points],[0]*(W*H)]},b"")
    world=loads(raw)
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
        "Victory Road draft unexpectedly active")
    require(all(native_walkable(world,tiles,p)==allowed(*p) for p in points),"Victory Road collision mismatch")
    local={}
    for name,(_,landing,targets) in FLOORS.items():
        distances=[tile_path(world,tiles,landing,t) for t in targets]
        require(all(n and n==tile_path(world,tiles,t,landing) for n,t in zip(distances,targets)),"unsafe stairs approach")
        require(all(other==landing or tile_path(world,tiles,landing,other) is None for other in landings),"floor bypass")
        local[name]=distances
    if detached is not None:
        detached["victory_road"]=raw
    return {"map_reference":4074,"cells_checked":W*H,"landing_walks":local,"stairs_installed":False,
        "porch_blocked":not native_walkable(world,tiles,PORCH),"story_installed":False,
        "league_open":False,"badge_gate_checks_installed":0,"slides_installed":False,"engine_tested":False,
        "campaign_active":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_VICTORY_ROAD_KANTO_NEUTRAL_LAYOUT_SOURCE_ONLY",
        json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
