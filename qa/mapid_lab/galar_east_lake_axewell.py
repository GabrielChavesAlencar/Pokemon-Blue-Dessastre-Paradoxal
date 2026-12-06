"""B02c: East Lake Axewell original terrain; all ports and water stay closed."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from galar_rolling_fields import road_distance, validate_ids as rolling_reservations
from galar_postwick_pilot import (
    HERE, KANTO_MAP_ID, PERIMETER_TILES, PNG_SHA, PNG_SIZE, SHEET_NAMES,
    TABLE_SHA, check, dry_cells, loads, map_bytes, reachable, safe_file, table_values,
)

MID, KEY = 7042, "galar:swsh:east_lake_axewell"
SCHEMA = "blue-mapid-galar-east-lake-axewell-sealed-v1"
SIZE = 58, 38
MARKER = "MAPID_GALAR_B02C_EAST_LAKE_AXEWELL_SEALED_SOURCE_OK"
WATER, GRASS, PAVERS = 1072, 390, 401
NEIGHBORS = (
    (7002, "motostoke", "Motostoke", "C03"),
    (7044, "axews_eye", "Axew's Eye", "named_area"),
    (7047, "north_lake_miloch", "North Lake Miloch", "named_area"),
)
MARKS = {
    "rolling_fields":[39,36], "west_lake_axewell":[1,4],
    "motostoke":[34,1], "north_lake_miloch":[56,6],
    "motostoke_stair_foot":[34,4], "isthmus":[37,21],
    "shore_west_grass":[8,7], "optional_axews_eye":[16,22],
}
SEALED = {"rolling_fields":[39,37], "west_lake_axewell":[0,4],
          "motostoke":[34,0], "north_lake_miloch":[57,6]}
ISLAND = ({(x,y) for x in range(14,20) for y in range(19,26)}
          | {(x,y) for x in range(13,21) for y in range(21,24)})
STAIR_FOOT = ({(x,y) for x in range(31,38) for y in (1,2)}
              | {(x,y) for x in range(30,39) for y in (3,4)}
              | {(x,5) for x in range(29,40)})


def validate_ids(registry, candidate):
    # Also validates this map, Rolling Fields and West Lake Axewell.
    rolling_reservations(registry,candidate)
    for mid, slug, name, source_code in NEIGHBORS:
        key = "galar:swsh:"+slug
        row = registry["maps"].get(key,{})
        entries = [r for r in candidate["maps"] if r["id"] == mid or r["key"] == key]
        check(row.get("id") == mid and row.get("owner") == "galar" and
              row.get("state") == "reserved" and
              [k for k,r in registry["maps"].items() if r.get("id") == mid] == [key] and
              entries == [{"id":mid,"key":key,"name":name,"source_code":source_code,
                           "state":"reference_only"}],
              f"ambiguous reserved East Lake Axewell neighbor: {mid}")


def verify_route(dry, by):
    start, north = tuple(MARKS["rolling_fields"]), tuple(MARKS["motostoke"])
    island = tuple(MARKS["optional_axews_eye"])
    public = dry - by["I"]
    check(by["I"] <= dry and reachable(island,dry) == by["I"],
          "Axew's Eye silhouette must remain encircled by water")
    check({tuple(v) for k,v in MARKS.items() if k != "optional_axews_eye"} <= public and
          reachable(start,dry) == public and reachable(north,dry) == public,
          "public dry terrain is disconnected or touches water/island")
    roads = by["P"] | by["Q"]
    check({tuple(MARKS[k]) for k in SEALED} <= roads and roads == reachable(start,roads),
          "all boundary approaches must be linked on dry terrain without grass")
    check(north not in reachable(start,dry-{(x,21) for x in range(34,49)}),
          "an unreviewed alternate bypasses the strip between the lakes")
    return public,road_distance(start,north,roads)


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"]) == (SCHEMA,MID,KEY) and
          tuple(doc["size"]) == SIZE and doc["marks"] == MARKS and doc["sealed"] == SEALED,
          "wrong authored East Lake Axewell or sealed landmarks")
    w,h = SIZE
    rows = doc["rows"]
    glyphs = ".ABGIMPQ"
    check(len(rows)==h and all(len(row)==w and set(row)<=set(glyphs) for row in rows),
          "unreviewed East Lake Axewell terrain glyph")
    by = {c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s == c}
          for c in glyphs}
    edge = {(x,y) for y in range(h) for x in range(w) if x in (0,w-1) or y in (0,h-1)}
    check(edge <= by["B"] and {tuple(v) for v in SEALED.values()} <= by["B"],
          "whole outer edge and all four future connections must stay sealed")
    check(by["Q"] == STAIR_FOOT, "missing stone foot of the Motostoke stairs")
    check(by["I"] == ISLAND and tuple(MARKS["shore_west_grass"]) in by["G"] and len(by["G"])>=35,
          "missing reviewed island shape or west shore grass")
    check(len(by["A"])>=700 and len(by["M"])>=150 and
          all(reachable(min(by[c]),by[c])==by[c] for c in "AM") and
          not (reachable(min(by["A"]),by["A"]|by["M"]) & by["M"]),
          "Axewell and Miloch water bodies must remain distinct")
    layer = w*h
    cells = [0]*(layer*3)
    for y,row in enumerate(rows):
        for x,glyph in enumerate(row):
            index=y*w+x
            cells[index] = (808+x%2 if glyph=="B" else WATER if glyph in "AM" else
                            PAVERS if glyph=="Q" else 484+(x+y)%4 if glyph=="P" else
                            385+(x*3+y*7)%5)
            if glyph=="G":
                cells[index+layer]=GRASS
    verify_route(by["."]|by["I"]|by["G"]|by["P"]|by["Q"],by)
    return cells,by


def actual_passage(cells,by,passes,tags):
    used=set(cells)-{0}
    check(all(384<=t<min(len(passes),len(tags),384+16064//4) for t in used)
          and tags[WATER]==6 and tags[GRASS]==2
          and all(tags[t]==0 for t in used-{WATER,GRASS})
          and all(passes[t]&15==15 for t in PERIMETER_TILES | {WATER}),
          "wrong Kanto palette roles or walkable water")
    dry=dry_cells(*SIZE,cells,passes)
    check(dry == by["."]|by["I"]|by["G"]|by["P"]|by["Q"],
          "Kanto passage disagrees with authored shores or paving")
    return verify_route(dry,by)


def wrap_map(cells, pid):
    raw = map_bytes(*SIZE,cells,pid)
    world = loads(raw)
    check(world.name == "RPG::Map" and world.attrs["@tileset_id"] == pid and
          (world.attrs["@width"],world.attrs["@height"]) == SIZE and
          world.attrs["@events"] == {} and world.attrs["@encounter_list"] == [] and
          world.attrs["@autoplay_bgm"] is False and world.attrs["@autoplay_bgs"] is False,
          "unexpected serialized events, encounter, audio or map identity")
    return raw


def frozen_map(doc, atlas, pal, pid):
    check(pal["@tileset_name"].decode("ascii") in SHEET_NAMES and pal["@id"] == pid and
          len(atlas) == PNG_SIZE and sha256(atlas).hexdigest() == PNG_SHA and
          atlas.startswith(b"\x89PNG\r\n\x1a\n") and atlas[12:16] == b"IHDR" and
          struct.unpack_from(">II",atlas,16) == (256,16064) and
          all(sha256(pal[k].data).hexdigest() == v for k,v in TABLE_SHA.items()),
          "installed Outside palette differs from the exact verified Kanto source")
    cells, by = geometry(doc)
    dry,distance = actual_passage(cells,by,table_values(pal["@passages"])[1],table_values(pal["@terrain_tags"])[1])
    raw = wrap_map(cells,pid)
    return raw, {"marker":MARKER, "id":MID, "size":list(SIZE), "dry_cells":len(dry),
                 "openings":0, "routes_reserved":len(SEALED), "events":0, "encounters":0,
                 "dry_path_steps":distance, "island_isolated":len(by["I"]), "grass":len(by["G"]), "water":len(by["A"]|by["M"]),
                 "tracks_or_travel":False, "integrated":False, "native":False,
                 "atlas_sha256":PNG_SHA, "map_sha256":sha256(raw).hexdigest()}


def stage(game, output, doc):
    game, output = game.resolve(strict=True), output.resolve()
    check(not output.exists() and output.parent.is_dir() and
          not output.is_relative_to(game) and not game.is_relative_to(output),
          "new scratch output must be outside the Kanto input")
    validate_ids(*(json.loads((HERE/name).read_bytes())
                   for name in ("extended_registry.json","galar_lab_candidate.json")))
    index = loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(isinstance(index,dict) and KANTO_MAP_ID in index and MID not in index and
          not any(re.fullmatch(r"map0*7042\.rxdata",f.name,re.IGNORECASE)
                  for f in (game/"Data").iterdir()), "collision for 7042 or missing Kanto map")
    pid = loads(safe_file(game,"Data/Map276.rxdata",4_000_000)).attrs["@tileset_id"]
    catalog = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0 < pid < len(catalog) and
          catalog[pid] is not None and catalog[pid].name == "RPG::Tileset","unknown Kanto palette")
    pal = catalog[pid].attrs
    name = pal["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES, "unapproved graphic path")
    raw,receipt = frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/"Map7042.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"east-lake-axewell-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_east_lake_axewell.py <Kanto MapID Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_east_lake_axewell_layout.json").read_bytes())),indent=2))
