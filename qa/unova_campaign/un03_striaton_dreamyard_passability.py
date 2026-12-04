"""Static, real pilot collision rules for three preview rasters. No map index or mounting."""
from hashlib import sha256
import json

from source_inventory import loads, opening, require
from stage import serialize
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import GRASS, TREE, WALL, png_bytes
from prepare_sinnoh_nine_original_j11c import decode1, proposal, table1
from un02_route2_draft import NORTH_CLOSED_EDGE, NORTH_STOP, SOUTH, route_drawing
from un02_route2_passability import native_walkable, tile_path
from un03_striaton_dreamyard_preview import (CITY_E, CITY_E_IN, CITY_S, CITY_S_IN, D, GYM_VIEW,
                                             LINKS, R, S, YARD_STOP, YARD_W, YARD_W_IN, preview)

PALETTE=b"BlueLab_UnovaOpening"
LOCAL_TILESET_SLOT=1 # ephemeral list position, not a proposed game Tileset or MapID

def palette():
    png=png_bytes()
    files,report=opening.generate()
    digest=sha256(png).hexdigest()
    require(files["BlueOriginalOpening.png"]==png and report["tileset_sha256"]==digest,"palette bytes differ from pilot")
    obj=proposal("J10A_INTERIORS",digest,LOCAL_TILESET_SLOT)
    obj.attrs.update({"@name":PALETTE,"@tileset_name":PALETTE})
    tags=decode1(obj.attrs["@terrain_tags"])
    tags[GRASS]=2
    obj.attrs["@terrain_tags"]=table1(tags)
    # Roundtrip the same palette shape the native pilot stages, without a donor or map index.
    tables=loads(serialize([None,obj]))
    require(tables[LOCAL_TILESET_SLOT]==obj,"palette marshal roundtrip changed rule tables")
    return png,digest,tables

def map_objects(scenes,png):
    for scene in scenes.values():
        require("map_id" not in scene and "events" not in scene,"preview is not an installed map")
    return {name:loads(build_rxdata({**scene,"tileset_id":LOCAL_TILESET_SLOT},png))
            for name,scene in scenes.items()}

def borders(world,tiles):
    w,h=world.attrs["@width"],world.attrs["@height"]
    bound={(x,y) for x in range(w) for y in (0,h-1)}|{(x,y) for y in range(h) for x in (0,w-1)}
    return {p for p in bound if native_walkable(world,tiles,p)}

def validate_palette(tables):
    tile=tables[LOCAL_TILESET_SLOT]
    p=decode1(tile.attrs["@passages"])
    pr=decode1(tile.attrs["@priorities"])
    tags=decode1(tile.attrs["@terrain_tags"])
    require(tile.attrs["@tileset_name"]==PALETTE and tile.attrs["@autotile_names"]==[b""]*7
            and p[0]==0 and p[GRASS]==0 and tags[GRASS]==2 and sum(bool(t) for t in tags)==1
            and all(p[x]&15==15 and pr[x]==1 for x in (TREE,WALL)),
            "pilot palette invariants changed")
    return sha256(tile.attrs["@passages"].data).hexdigest()

def verify_collisions(worlds,tables,existing_route):
    require(set(worlds)=={R,S,D} and all(not w.attrs["@events"] and not w.attrs["@encounter_list"]
                                        for w in [*worlds.values(),existing_route]),
            "collision proof may not contain native events, encounters or extra maps")
    expect={R:{SOUTH,NORTH_CLOSED_EDGE},S:{CITY_S,CITY_E},D:{YARD_W}}
    require(borders(existing_route,tables)=={SOUTH} and not native_walkable(existing_route,tables,NORTH_CLOSED_EDGE),
            "original Route 2 north border must stay closed")
    require(all(borders(worlds[k],tables)==v for k,v in expect.items()),"unexpected walkable border in pilot palette")
    reciprocal=[]
    for left,right in LINKS:
        for (src,threshold,arrival),(dst,dst_threshold,dst_arrival) in ((left,right),(right,left)):
            require(threshold!=arrival and dst_threshold!=dst_arrival
                    and tile_path(worlds[src],tables,arrival,threshold)==1
                    and tile_path(worlds[dst],tables,dst_arrival,dst_threshold)==1,
                    "native passage table blocks a candidate landing or threshold")
            reciprocal.append({"from":src,"exit":threshold,"to":dst,"landing":dst_arrival})
    lengths={}
    for k,a,b in ((R,SOUTH,NORTH_STOP),(S,CITY_S_IN,CITY_E_IN),(D,YARD_W_IN,YARD_STOP)):
        world=worlds[k]
        n=tile_path(world,tables,a,b)
        require(n is not None and n>=15 and tile_path(world,tables,b,a)==n,
                "pilot palette breaks a forward/return path")
        lengths[k]=n
    # The gym's facade can be approached but no tile inside its shell may be used as an entrance.
    require(native_walkable(worlds[S],tables,GYM_VIEW) and
            all(not native_walkable(worlds[S],tables,(x,6)) for x in range(18,27)),
            "gym reference silhouette must remain a wall")
    return reciprocal,lengths

def inspect():
    _,scenes=preview()
    png,png_sha,tables=palette()
    palette_hash=validate_palette(tables)
    worlds=map_objects(scenes,png)
    existing=map_objects({R:route_drawing()},png)[R]
    reciprocal,lengths=verify_collisions(worlds,tables,existing)
    return {"palette_png_sha256":png_sha,"passage_table_sha256":palette_hash,"pilot_recipe":"UR03 BlueLab_UnovaOpening",
            "lengths_using_native_passage_table":lengths,"reciprocal_proposals":reciprocal,"original_route2_north_closed":True,
            "mapinfos_generated":False,"native_events":0,"maps_mounted":0,"native_tested":False,
            "can_install":False,"can_open_UN03":False}

if __name__=="__main__":
    print("UNOVA_UN03_STRIATON_DREAMYARD_NATIVE_PALETTE_SOURCE_ONLY",json.dumps(inspect(),sort_keys=True))
