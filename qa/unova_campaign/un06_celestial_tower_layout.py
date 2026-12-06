"""Five authored Celestial Tower landings; no installed stairs or bell."""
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

W,H=45,44
EXIT=(6,43)
BELFRY=(9,6)
TOWER_SLOT=13
TOWER_NAME="Graveyard tower interior.png"
TOWER_SHA="dd5181371693148f0393c31ef7505f63d5460a565aacbe6ccb50202820d039cb"
FLOORS={
    "entrance":((3,33,11,42),(6,40),((6,42),(9,37))),
    "stair_2":((17,32,26,41),(19,39),((23,34),(20,36))),
    "stair_3":((31,22,41,31),(34,29),((39,24),(36,26))),
    "stair_4":((21,12,29,19),(23,17),((27,14),(25,15))),
    "belfry":((6,4,16,11),(14,9),(BELFRY,(10,9))),
}

def probe(archive,*,detached=None):
    t=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]["unova:bw:celestial_tower"]
    require((t["id"],t["owner"],t["state"])==(4012,"unova","reserved"),"tower reference changed")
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
        return (x,y)==EXIT or any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in FLOORS.values())
    points=[(x,y) for y in range(H) for x in range(W)]
    landings={start for _,start,_ in FLOORS.values()}
    raw=build_rxdata({"width":W,"height":H,"tileset_id":TOWER_SLOT,"layers":[
        [picked[FLOOR_ALT] if p in landings else picked[FLOOR] for p in points],
        [0 if allowed(*p) else picked[WALL] for p in points],[0]*(W*H)]},b"")
    world=loads(raw)
    require(borders(world,tiles)=={EXIT} and not world.attrs["@events"] and not world.attrs["@encounter_list"],
        "tower draft unexpectedly active")
    require(all(native_walkable(world,tiles,p)==allowed(*p) for p in points),"tower collision mismatch")
    local={}
    for name,(_,landing,targets) in FLOORS.items():
        distances=[tile_path(world,tiles,landing,t) for t in targets]
        require(all(n and n==tile_path(world,tiles,t,landing) for n,t in zip(distances,targets)),"unsafe stairs approach")
        require(all(other==landing or tile_path(world,tiles,landing,other) is None for other in landings),"floor bypass")
        local[name]=distances
    if detached is not None:
        detached["tower"]=raw
    return {"map_reference":4012,"cells_checked":W*H,"landing_walks":local,"stairs_installed":False,
        "bell_installed":False,"engine_tested":False,"campaign_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN06_CELESTIAL_TOWER_KANTO_LAYOUT_SOURCE_ONLY",
        json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
