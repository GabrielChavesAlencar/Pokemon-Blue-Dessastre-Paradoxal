"""B02c: original Meetup Spot outdoor terrain, sealed from rail and Rolling Fields."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from galar_postwick_pilot import (
    HERE, KANTO_MAP_ID, PERIMETER_TILES, PNG_SHA, PNG_SIZE, SHEET_NAMES,
    TABLE_SHA, check, dry_cells, loads, map_bytes, reachable, safe_file, table_values,
)
from galar_wedgehurst import GOLD

MID, KEY = 7038, "galar:swsh:meetup_spot"
SCHEMA = "blue-mapid-galar-meetup-spot-sealed-v1"
SIZE = 36, 24
STATION = 24, 7, 9, 5
GAP = set(range(13, 18))
MARKS = {"station_forecourt":[28,12], "meeting_plaza":[15,15],
         "rolling_fields_approach":[15,1]}
SEALED = {"station_door":[28,11], "rolling_fields":[15,0]}
MARKER = "MAPID_GALAR_B02C_MEETUP_SPOT_SEALED_SOURCE_OK"
GLYPHS = ".BFPQS"


def validate_ids(registry, candidate):
    check(registry.get("schema") == "blue-mapid-lab-extended-v1" and
          candidate.get("schema") == "blue-mapid-planned-regional-v1" and
          candidate.get("owner") == "galar" and candidate.get("slug") == "swsh",
          "wrong regional reservation inputs")
    for mid, key, name in (
        (MID, KEY, "Meetup Spot"),
        (7039, "galar:swsh:rolling_fields", "Rolling Fields"),
    ):
        row = registry["maps"].get(key,{})
        entries = [r for r in candidate["maps"] if r["id"] == mid or r["key"] == key]
        check(row.get("id") == mid and row.get("owner") == "galar" and
              row.get("state") == "reserved" and
              [k for k,r in registry["maps"].items() if r.get("id") == mid] == [key] and
              entries == [{"id":mid, "key":key, "name":name, "source_code":"named_area",
                           "state":"reference_only"}],
              f"ambiguous reserved Galar identity: {mid}")


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"]) == (SCHEMA,MID,KEY) and
          tuple(doc["size"]) == SIZE and doc["marks"] == MARKS and doc["sealed"] == SEALED,
          "wrong authored Meetup Spot or two sealed approaches")
    w,h = SIZE
    rows = doc["rows"]
    check(len(rows) == h and all(len(row) == w and set(row) <= set(GLYPHS) for row in rows),
          "unknown layout cells, including unsupported encounter grass/water")
    by = {c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s == c}
          for c in GLYPHS}
    edge = {(x,y) for y in range(h) for x in range(w) if x in (0,w-1) or y in (0,h-1)}
    check(edge <= by["B"] and {(x,0) for x in GAP} <= by["B"],
          "whole map perimeter and all five northern caps must stay sealed")
    bx,by0,bw,bh = STATION
    check(by["S"] == {(x,y) for y in range(by0,by0+bh) for x in range(bx,bx+bw)}
          and tuple(SEALED["station_door"]) in by["S"],
          "eastern station facade or sealed station door changed")
    fence = ({(x,4) for x in range(2,34) if x not in GAP}
             | {(x,21) for x in range(2,34)} | {(x,y) for y in range(5,21) for x in (2,33)})
    check(by["F"] == fence and {(x,4) for x in GAP} <= by["P"]
          and {(x,y) for x in GAP for y in range(1,4)} <= by["P"]
          and {(x,y) for x in range(w) if x not in GAP for y in range(1,4)} <= by["B"],
          "north fence requires one five-wide opening and no bypass")
    wsize = w*h
    cells = [0] * (wsize*3)
    for y,row in enumerate(rows):
        for x,s in enumerate(row):
            idx = y*w+x
            floor = 385 + (3*x+7*y)%5
            if s in "BS": floor = 808+x%2
            if s == "P": floor = 484+(x+y)%4
            if s == "Q": floor = 401
            if s == "F":
                cells[idx+wsize] = 1668 if rows[y][x-1] == "F" or rows[y][x+1] == "F" else 1665
            if s == "S":
                off = x-bx
                col = off if off < 2 else 4-(bw-1-off) if off >= bw-2 else 2
                cells[idx+wsize] = GOLD[y-by0][col]
            cells[idx] = floor
    dry = by["."] | by["P"] | by["Q"]
    verify_route(dry, by)
    return cells, by


def verify_route(dry, by):
    start, north = tuple(MARKS["station_forecourt"]), tuple(MARKS["rolling_fields_approach"])
    check({tuple(x) for x in MARKS.values()} <= dry and
          dry == reachable(start, dry) == reachable(north, dry) and
          not (dry & (by["B"] | by["S"] | by["F"])), "public courtyard disconnected or seal open")
    gate = {(x,4) for x in GAP}
    check(north not in reachable(start,dry-gate), "path bypasses the one northern gap")
    return dry


def actual_passage(cells, by, passes, tags):
    used = set(cells)-{0}
    check(all(384 <= t < min(len(passes),len(tags),384+16064//4) and tags[t] == 0 for t in used)
          and all(passes[t]&15 == 15 for t in PERIMETER_TILES),
          "wrong Kanto passage/terrain roles or field encounter tag")
    dry = dry_cells(*SIZE,cells,passes)
    check(dry == by["."] | by["P"] | by["Q"], "Kanto passes disagree with sealed terrain")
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
    dry = actual_passage(cells,by,table_values(pal["@passages"])[1],table_values(pal["@terrain_tags"])[1])
    raw = wrap_map(cells,pid)
    return raw, {"marker":MARKER, "id":MID, "size":list(SIZE), "dry_cells":len(dry),
                 "openings":0, "north_approach_width":len(GAP), "events":0, "encounters":0,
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
          not any(re.fullmatch(r"map0*7038\.rxdata",f.name,re.IGNORECASE)
                  for f in (game/"Data").iterdir()), "collision for 7038 or missing Kanto map")
    pid = loads(safe_file(game,"Data/Map276.rxdata",4_000_000)).attrs["@tileset_id"]
    catalog = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0 < pid < len(catalog) and
          catalog[pid] is not None and catalog[pid].name == "RPG::Tileset","unknown Kanto palette")
    pal = catalog[pid].attrs
    name = pal["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES, "unapproved graphic path")
    raw,receipt = frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/"Map7038.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"meetup-spot-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_meetup_spot.py <Kanto MapID Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_meetup_spot_layout.json").read_bytes())),indent=2))
