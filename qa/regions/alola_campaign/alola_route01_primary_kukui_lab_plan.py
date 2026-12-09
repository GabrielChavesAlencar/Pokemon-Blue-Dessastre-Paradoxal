"""Detached study of the Kukui lab ground floor, not a playable map.

The positions translate the visible scene into a 2D draft. The screenshot is
not a full top-down survey; this does not open or model the loft/basement.
"""
import json
from pathlib import Path
from hashlib import sha256

from alola_home_compile import FRLG_HOME, FRLG_SLOT, SHA, SHEET, attr_table
from alola_school_interior_plan import connected, rect
from alola_trainers_school import map_bytes, read
from server.ruby_marshal import loads, text

ROOT = Path(__file__).resolve().parents[3]
ID = 6031
KEY = "alola:usum:professor_lab"
SIZE = (20, 16)
DOOR, LANDING = (10, 14), (10, 13)
KUKUI, KUKUI_APPROACH = (10, 7), (10, 8)
RUG = (6, 8, 13, 10)
DECOR = {
    "aquarium": (13, 2, 14, 3),
    "cabinet": (15, 7, 16, 8),
    "sealed_basement_stair": (17, 8, 17, 10),
    "sealed_loft_ladder": (2, 3, 2, 5),
}
TILES = {".": 760, "#": 542, "f": 416, "d": 542}
RUG_TILES = ((1171,1172,1173),(1179,1180,1181),(1187,1188,1189))
FIXTURES = {
    "aquarium": ((2150,2151),(2166,2167)),
    "cabinet": ((1797,1798),(1797,1798)),
    "sealed_basement_stair": ((1932,),(1932,),(1932,)),
    "sealed_loft_ladder": ((1933,),(1933,),(1933,)),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def plan(registry):
    maps = registry["maps"]
    need([k for k, v in maps.items() if v.get("id") == ID] == [KEY] and
         maps[KEY].get("owner") == "alola", "Map6031 is not owned by Kukui lab")
    w, h = SIZE
    room = rect((2,2,17,13))
    furniture = set().union(*(rect(box) for box in DECOR.values()))
    need(DOOR not in room and furniture <= room, "room edge or decor changed")
    floor = room - furniture
    need({KUKUI, KUKUI_APPROACH} <= floor and rect(RUG) <= floor,
         "rug or meeting approach obscured")
    need(connected(LANDING,floor) == floor, "disconnected authored ground floor")
    need(abs(DOOR[0]-LANDING[0])+abs(DOOR[1]-LANDING[1]) == 1, "entry not adjacent")
    rows = ["".join("." if (x,y) in floor else "f" if (x,y) in furniture else
                    "d" if (x,y)==DOOR else "#" for x in range(w)) for y in range(h)]
    return rows


def tile_draft(registry):
    rows=plan(registry)
    w, _ = SIZE
    base=[TILES[cell] for row in rows for cell in row]
    for x,y in rect(RUG):
        col=0 if x==RUG[0] else 2 if x==RUG[2] else 1
        base[x+y*w]=RUG_TILES[y-RUG[1]][col]
    for name, box in DECOR.items():
        tiles=FIXTURES[name]
        need(len(tiles)==box[3]-box[1]+1 and all(len(row)==box[2]-box[0]+1 for row in tiles),
             "fixture no longer fits its silhouette")
        for y, row in enumerate(tiles,box[1]):
            for x,t in enumerate(row,box[0]):
                base[x+y*w]=t
    for x in range(2,18):
        base[x+w]=505 if x in (7,12,16) else 497
    return rows,base


def compile_sealed(frlg, registry, *, slot):
    pic = read(frlg,f"Graphics/Tilesets/{SHEET}.png")
    need(sha256(pic).hexdigest()==SHA and type(slot) is int and slot>0,
         "unexpected Kanto interior sheet or destination slot")
    source_home = loads(read(frlg,f"Data/Map{FRLG_HOME:03}.rxdata"))
    need(source_home.attrs["@tileset_id"]==FRLG_SLOT, "FRLG interior slot changed")
    source = loads(read(frlg,"Data/Tilesets.rxdata"))[FRLG_SLOT].attrs
    need(text(source["@tileset_name"])==SHEET, "wrong Kanto interior palette")
    flags,pri,tags = (attr_table(source,k) for k in ("@passages","@priorities","@terrain_tags"))
    rows,base=tile_draft(registry)
    for role, tile in zip("".join(rows),base,strict=True):
        need(tile<len(flags) and flags[tile]&15==(0 if role=="." else 15) and
             pri[tile]==0 and tags[tile]==0, f"unexpected physical role of Kanto tile {tile}")
    zero=[0]*len(base)
    result=map_bytes({"size":list(SIZE)},(base,zero,zero),slot)
    need(loads(result).attrs["@events"]=={}, "plan added an unapproved event")
    return result


if __name__ == "__main__":
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_text(encoding="utf8"))
    draft=plan(registry)
    print(json.dumps({"map":ID,"size":SIZE,"walkable":sum(row.count(".") for row in draft),
        "marker":"ALOLA_PRIMARY_KUKUI_LAB_PLAN_SOURCE_OK","visual_release_ready":False,
        "opened_ports":0,"installed":False},sort_keys=True))
