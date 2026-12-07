"""Seven authored isolated Dragonspiral landings; no story or traversal installed."""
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
from un07_dragonspiral_lower_layout import W as LOW_W,H as LOW_H,probe as lower_source

W,H=78,57
PORCH=(8,33)
EXIT=(8,32)
TOWER_SLOT=13
TOWER_NAME="Graveyard tower interior.png"
TOWER_SHA="dd5181371693148f0393c31ef7505f63d5460a565aacbe6ccb50202820d039cb"
FLOORS={
    "vestibule":((4,19,15,32),(8,30),((13,20),(8,32))),
    "broken_columns":((22,5,37,18),(24,16),((34,7),(23,17))),
    "outer_vault":((44,5,57,17),(46,16),((55,7),(45,16))),
    "spiral_walk":((60,8,74,20),(62,18),((72,10),(61,18))),
    "crossing":((46,26,57,39),(48,37),((55,27),(47,38))),
    "upper_court":((62,32,75,48),(64,46),((73,34),(63,47))),
    "summit":((12,38,32,54),(15,52),((29,40),(13,53))),
}
# Solid authored debris forces a short detour without any field move.
DEBRIS=({(x,25) for x in range(7,13)}|{(x,12) for x in range(26,35)}|
        {(x,13) for x in range(46,55)}|{(68,y) for y in range(10,17)}|
        {(x,32) for x in range(47,55)}|{(x,40) for x in range(65,74)})

def probe(archive,*,detached=None):
    t=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]["unova:bw:dragonspiral_tower"]
    require((t["id"],t["owner"],t["state"])==(4017,"unova","reserved"),"tower reference changed")
    validate_archive(archive)
    def member(name,limit):
        b=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+name],stderr=subprocess.PIPE,timeout=30)
        require(0<len(b)<=limit,"unexpected archive member size")
        return b
    table,png=member("Data/Tilesets.rxdata",150_000),member("Graphics/Tilesets/"+TOWER_NAME,1_000_000)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==TOWER_SHA,"wrong tower art")
    tiles=loads(table)
    palette=tiles[TOWER_SLOT]
    art=Image.open(BytesIO(png)).convert("RGBA")
    p,prio,tags=(passability_table(palette.attrs[n]) for n in ("@passages","@priorities","@terrain_tags"))
    neutral={i:0 for i in range(384,min(len(p),len(prio),len(tags))) if prio[i]==0 and tags[i]==0}
    picked={0:0}
    for e,color,solid in ((FLOOR,(149,144,156),False),(FLOOR_ALT,(128,121,144),False),(WALL,(90,88,108),True)):
        picked[e],_=choose_id(art,p,prio,neutral,e,("tower neutral",color,solid,.40),set(picked.values()))
    def allowed(x,y):
        return (x,y) not in DEBRIS and any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in FLOORS.values())
    points=[(x,y) for y in range(H) for x in range(W)]
    landings={start for _,start,_ in FLOORS.values()}
    raw=build_rxdata({"width":W,"height":H,"tileset_id":TOWER_SLOT,"layers":[
        [picked[FLOOR_ALT] if p in landings else picked[FLOOR] for p in points],
        [0 if allowed(*p) else picked[WALL] for p in points],[0]*(W*H)]},b"")
    world=loads(raw)
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
        "tower draft unexpectedly active")
    require(all(native_walkable(world,tiles,p)==allowed(*p) for p in points),"tower collision mismatch")
    snapshots={}
    lower_source(archive,detached=snapshots)
    old=loads(snapshots["dragonspiral_lower"])
    require(all(native_walkable(world,tiles,(x,y))==native_walkable(old,tiles,(x,y))
        for y in range(LOW_H) for x in range(LOW_W)),"upper layout changed verified lower collision")
    local={}
    for name,(_,landing,targets) in FLOORS.items():
        distances=[tile_path(world,tiles,landing,t) for t in targets]
        require(all(n and n==tile_path(world,tiles,t,landing) for n,t in zip(distances,targets)),"unsafe stairs approach")
        require(all(other==landing or tile_path(world,tiles,landing,other) is None for other in landings),"floor bypass")
        local[name]=distances
    if detached is not None:
        detached["dragonspiral_full"]=raw
    return {"map_reference":4017,"cells_checked":W*H,"landing_walks":local,"stairs_installed":False,
        "porch_blocked":not native_walkable(world,tiles,PORCH),"story_installed":False,
        "preserved_lower_cells":LOW_W*LOW_H,"summit_active":False,"legendary_selected":False,"engine_tested":False,
        "campaign_active":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_DRAGONSPIRAL_FULL_KANTO_LAYOUT_SOURCE_ONLY",
        json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
