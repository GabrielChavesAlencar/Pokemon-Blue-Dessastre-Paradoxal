"""Draft Kanto-colored sage locations. In-memory, no map or capability is installed."""
from pathlib import Path
import json
import sys

from source_inventory import ROOT, loads, require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable, tile_path
from un03_striaton_dreamyard_passability import borders
from un03_kanto_corridor_draft import source_cases

SIX = {"dreamyard":4018, "relic_castle":4046, "cold_storage":4015, "chargestone_cave":4014,
       "route_18":4063, "route_14":4059}

def layout(name, roles, palette):
    width,height=(39,34) if name=="relic_castle" else (46,34)
    grass=roles["grass"]["tile"]
    path=roles["path"]["tile"]
    water=roles["water_barrier"]["tile"]
    stone=roles["rock_barrier"]["tile"]
    border=roles["fence_barrier"]["tile"]
    trim=roles["trim_passable"]["tile"]
    base=[grass]*(width*height)
    over=[0]*(width*height)
    roof=[0]*(width*height)
    def paint(plane,tile,x0,x1,y0,y1):
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                plane[y*width+x]=tile
    if name=="relic_castle":
        # A neutral sandstone court with two distinct niches, not the DS map.
        paint(base,path,2,width-3,2,height-3)
        paint(over,stone,5,13,7,8)
        paint(over,stone,25,33,7,8)
        paint(over,stone,10,14,16,19)
        paint(over,stone,24,28,16,19)
        paint(over,trim,17,21,8,9)
        entry,land,sage=(19,30),(19,20),(19,10)
        optional=(31,13)
        docks=None
    else:
        # Keep the trial islands physically dry and split by untouched water.
        paint(base,water,1,width-2,1,height-2)
        paint(base,grass,2,15,3,30)
        paint(base,grass,30,43,3,30)
        paint(base,path,7,15,21,24)
        paint(base,path,30,39,8,23)
        paint(over,stone,34,37,27,28)
        paint(over,trim,37,39,6,7)
        entry,land,sage=(7,26),(32,22),(38,10 if name=="route_14" else 13)
        optional=None
        docks=((15,22),(30,22))
        if name=="route_14":
            paint(base,grass,21,24,19,23)
            paint(over,trim,22,23,20,21)
    paint(over,border,0,width-1,0,0)
    paint(over,border,0,width-1,height-1,height-1)
    paint(over,border,0,0,0,height-1)
    paint(over,border,width-1,width-1,0,height-1)
    raw=build_rxdata({"width":width,"height":height,"tileset_id":1,"layers":[base,over,roof]},b"")
    world=loads(raw)
    tiles=[None,palette]
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "extra event/door or open boundary")
    require(tile_path(world,tiles,land,sage),"sage is unreachable from the landing")
    if docks:
        require(tile_path(world,tiles,entry,docks[0]) and tile_path(world,tiles,docks[1],sage) and
                tile_path(world,tiles,entry,sage) is None,"water gate may be bypassed on dry ground")
        require(not native_walkable(world,tiles,(18,22)) and not native_walkable(world,tiles,(27,22)),
                "landing channel is not protected by collision")
    else:
        require(tile_path(world,tiles,entry,sage) and tile_path(world,tiles,entry,optional),
                "optional Volcarona court or sage lacks a dry route")
    return raw,{"cells":width*height,"entry":entry,"landing":land,"sage":sage,"docks":docks,
                "volcarona_niche":optional,"doors":0,"native_tested":False}

def probe(archive,*,detached=None):
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for name,mid in SIX.items():
        row=reg["unova:bw:"+name]
        require((row["owner"],row["id"],row["state"])==("unova",mid,"reserved"),"unexpected sage map reservation")
    known,palette=source_cases(archive)
    entries={}
    for name in ("relic_castle","route_18","route_14"):
        raw,receipt=layout(name,known["tiles"],palette)
        entries[name]={"map_reference":SIX[name],**receipt}
        if detached is not None:
            detached[name]=raw
    return {"new_layout_sources":entries,"prior_layout_references":{n:SIX[n] for n in
            ("dreamyard","cold_storage","chargestone_cave")},"installed":False,
            "native_hms_proved":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN11_SAGE_KANTO_LAND_AND_WATER_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
