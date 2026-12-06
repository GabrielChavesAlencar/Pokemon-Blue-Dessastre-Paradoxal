"""Kanto BW1 Chargestone mouth draft; no portal, flying object, or encounter mounted."""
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
from generate_sinnoh_original_j10a import COUNTER,FLOOR,FLOOR_ALT,LAMP,ROCK,RUG,SHELF,WALL,at,fill,validate_scene,walkable
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_corridor_draft import choose_id
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA,main as validate_archive
from un03_striaton_dreamyard_passability import borders

W,H=40,30
SOUTH=(19,29)
ENTRY=(19,28)
THRESHOLD=(19,13)
BEFORE=(19,14)
UPPER=(19,7)
CAVES="0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"

def drawing(moved=False):
    s=opening.layout("Chargestone | Kanto",W,H,FLOOR)
    fill(s,0,17,16,21,28,FLOOR_ALT)
    fill(s,1,1,13,W-2,13,WALL)
    at(s,1,*THRESHOLD,0 if moved else ROCK)
    fill(s,1,5,5,12,8,ROCK)
    fill(s,1,27,6,34,10,ROCK)
    fill(s,1,23,20,28,23,ROCK)
    fill(s,1,6,17,12,21,ROCK)
    fill(s,0,30,16,36,20,RUG)
    fill(s,1,4,23,7,25,SHELF)
    fill(s,1,25,25,29,27,COUNTER)
    at(s,1,33,18,LAMP)
    at(s,1,15,9,LAMP)
    at(s,1,*SOUTH,0)
    s["access"]=[SOUTH]
    s["landmarks"]=[ENTRY,BEFORE]+([UPPER] if moved else [])
    return validate_scene(s)

def probe(archive,*,detached=None):
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for slug,mid in (("route_06",4051),("chargestone_cave",4014),("ns_castle",4040)):
        row=reg["unova:bw:"+slug]
        require((row["owner"],row["id"],row["state"])==("unova",mid,"reserved"),"unexpected reservation")
    validate_archive(archive)
    def member(name,limit):
        raw=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+name],
                                    stderr=subprocess.PIPE,timeout=30)
        require(0<len(raw)<=limit,"bad source member")
        return raw
    table=member("Data/Tilesets.rxdata",150_000)
    png=member("Graphics/Tilesets/Caves.png",4_000_000)
    require(sha256(table).hexdigest()==TILESET_TABLE_SHA and sha256(png).hexdigest()==CAVES,"unexpected Kanto assets")
    tiles=loads(table)
    palette=tiles[6]
    passages=passability_table(palette.attrs["@passages"])
    priorities=passability_table(palette.attrs["@priorities"])
    terrain=passability_table(palette.attrs["@terrain_tags"])
    bitmap=Image.open(BytesIO(png)).convert("RGBA")
    neutral={n:0 for n in range(384,min(len(passages),len(priorities),len(terrain)))
             if priorities[n]==0 and terrain[n]==0}
    roles={FLOOR:("stone_floor",(115,113,117),False,.95),
           FLOOR_ALT:("neutral_teal_floor",(102,148,142),False,.91),
           ROCK:("stone_barrier",(82,78,98),True,.42),
           WALL:("cave_wall",(67,74,81),True,.50),
           RUG:("flat_silt",(120,120,139),False,.91),
           SHELF:("dense_stone",(93,100,127),True,.37),
           COUNTER:("ore_edge",(118,127,117),True,.42),
           LAMP:("small_gleam",(143,156,151),False,.18)}
    art={0:0}
    for tag,role in roles.items():
        art[tag],_=choose_id(bitmap,passages,priorities,neutral,tag,role,set(art.values()))
        require(terrain[art[tag]]==0,"Chargestone draft must not auto-slide")
    states={}
    for opened in (False,True):
        s=drawing(opened)
        raw=build_rxdata({**s,"tileset_id":6,"layers":[
            *[[art[n] for n in layer] for layer in s["layers"][:2]],[0]*(W*H)]},png)
        m=loads(raw)
        require(borders(m,tiles)=={SOUTH} and not m.attrs["@events"] and not m.attrs["@encounter_list"],
                "unexpected cave exits or events")
        require(all(native_walkable(m,tiles,(x,y))==walkable(s,x,y) for y in range(H) for x in range(W)),
                "retained stock collision differs")
        states[opened]=m
        if detached is not None:
            detached["after" if opened else "before"]=raw
    closed,trial=states[False],states[True]
    require(tile_path(closed,tiles,ENTRY,BEFORE) and not tile_path(closed,tiles,ENTRY,UPPER),
            "pre-crystal gallery not actually isolated")
    distance=tile_path(trial,tiles,ENTRY,UPPER)
    require(distance and distance==tile_path(trial,tiles,UPPER,ENTRY),"trial barrier unsafe on return")
    flips=[(x,y) for y in range(H) for x in range(W)
           if native_walkable(closed,tiles,(x,y))!=native_walkable(trial,tiles,(x,y))]
    require(flips==[THRESHOLD],"hypothetical movement changed extra terrain")
    return {"map_reference":4014,"tileset_slot":6,"cells_per_state":W*H,"trial_crossing_steps":distance,
            "ice_tags":0,"draft_crystal_slot":THRESHOLD,"route_portal_installed":False,
            "crystal_event_installed":False,"engine_tested":False,"campaign_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN06_CHARGESTONE_KANTO_NEUTRAL_GALLERY_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
