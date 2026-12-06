"""B02c: authored Rolling Fields outdoor terrain only, without active borders."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from galar_meetup_spot import validate_ids as meetup_reservations
from galar_postwick_pilot import (
    HERE, KANTO_MAP_ID, PERIMETER_TILES, PNG_SHA, PNG_SIZE, SHEET_NAMES,
    TABLE_SHA, check, dry_cells, loads, map_bytes, reachable, safe_file, table_values,
)

MID, KEY = 7039, "galar:swsh:rolling_fields"
SCHEMA = "blue-mapid-galar-rolling-fields-sealed-v1"
SIZE = 60, 42
MARKER = "MAPID_GALAR_B02C_ROLLING_FIELDS_SEALED_SOURCE_OK"
WATER, GRASS = 1072, 390
NEIGHBORS = (
    (7040, "dappled_grove", "Dappled Grove"),
    (7042, "east_lake_axewell", "East Lake Axewell"),
    (7043, "west_lake_axewell", "West Lake Axewell"),
    (7045, "south_lake_miloch", "South Lake Miloch"),
)
MARKS = {
    "meetup_spot":[25,40], "dappled_grove":[1,25],
    "west_lake_axewell":[12,1], "east_lake_axewell":[39,1],
    "south_lake_miloch":[56,1], "south_axewell_shore":[25,19],
    "main_path_bend":[39,21], "eastern_ring_center":[46,26], "miloch_overlook":[51,25],
}
SEALED = {
    "meetup_spot":[25,41], "dappled_grove":[0,25],
    "west_lake_axewell":[12,0], "east_lake_axewell":[39,0],
    "south_lake_miloch":[56,0],
}
EAST_RING = {(x,y) for x in range(42,51) for y in range(23,30)
             if y <= 24 or y >= 28 or x <= 43 or x >= 49}
EAST_CENTER = {(x,y) for x in range(44,49) for y in range(25,28)}


def validate_ids(registry, candidate):
    meetup_reservations(registry,candidate)
    for mid, slug, name in NEIGHBORS:
        key = "galar:swsh:" + slug
        row = registry["maps"].get(key,{})
        entries = [r for r in candidate["maps"] if r["id"] == mid or r["key"] == key]
        check(row.get("id") == mid and row.get("owner") == "galar" and
              row.get("state") == "reserved" and
              [k for k,r in registry["maps"].items() if r.get("id") == mid] == [key] and
              entries == [{"id":mid,"key":key,"name":name,
                           "source_code":"named_area","state":"reference_only"}],
              f"ambiguous reserved Rolling Fields neighbor: {mid}")


def road_distance(start, goal, roads):
    todo = deque([(start,0)])
    visited = {start}
    while todo:
        (x,y),distance = todo.popleft()
        if (x,y) == goal:
            return distance
        for sx,sy in ((1,0),(-1,0),(0,1),(0,-1)):
            step = (x+sx,y+sy)
            if step in roads and step not in visited:
                visited.add(step)
                todo.append((step,distance+1))
    raise ValueError("no paved main path through Rolling Fields")


def verify_route(dry, by):
    start = tuple(MARKS["meetup_spot"])
    roads = by["P"]
    check({tuple(v) for v in MARKS.values()} <= dry and dry == reachable(start,dry),
          "unreachable dry land or reviewed landmark")
    check({tuple(MARKS[key]) for key in SEALED} <= roads and
          tuple(MARKS["south_axewell_shore"]) in roads and reachable(start,roads) == roads,
          "the signed approaches must meet through a dry path without tall grass")
    one,two = start,tuple(MARKS["east_lake_axewell"])
    no_bend = roads-{(x,y) for x in range(30,36) for y in (20,21,22)}
    check(two not in reachable(one,no_bend), "main route bypasses the bends at Axewell")
    return road_distance(one,two,roads)


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"]) == (SCHEMA,MID,KEY) and
          tuple(doc["size"]) == SIZE and doc["marks"] == MARKS and doc["sealed"] == SEALED,
          "wrong authored Rolling Fields or sealed landmarks")
    w,h = SIZE
    rows = doc["rows"]
    glyphs = ".ABGMP"
    check(len(rows) == h and all(len(row) == w and set(row) <= set(glyphs) for row in rows),
          "unapproved Rolling Fields terrain glyph")
    by = {c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s == c}
          for c in glyphs}
    edge = {(x,y) for y in range(h) for x in range(w) if x in (0,w-1) or y in (0,h-1)}
    check(edge <= by["B"] and {tuple(x) for x in SEALED.values()} <= by["B"],
          "native and future borders must stay sealed; no direct path to Motostoke")
    check(EAST_RING <= by["G"] and EAST_CENTER <= by["."] and len(by["G"]) >= 100,
          "reviewed grass ring or inert central ground missing")
    check(len(by["A"]) >= 250 and len(by["M"]) >= 80 and
          all(reachable(min(by[c]),by[c]) == by[c] for c in "AM") and
          not (reachable(min(by["A"]),by["A"]|by["M"]) & by["M"]),
          "Axewell and Miloch must remain distinct water bodies")
    for x,y in by["M"]:
        check((x-1,y) in by["M"]|by["B"],"Miloch water has an unapproved dry-bank entry")
    count = w*h
    cells = [0]*(count*3)
    for y,row in enumerate(rows):
        for x,glyph in enumerate(row):
            idx=y*w+x
            cells[idx] = (808+x%2 if glyph=="B" else WATER if glyph in "AM" else
                          484+(x+y)%4 if glyph=="P" else 385+(x*3+y*7)%5)
            if glyph=="G":
                cells[idx+count]=GRASS
    verify_route(by["."]|by["G"]|by["P"],by)
    return cells,by


def actual_passage(cells, by, passes, tags):
    used = set(cells)-{0}
    check(all(384 <= t < min(len(passes),len(tags),384+16064//4) for t in used)
          and tags[WATER] == 6 and tags[GRASS] == 2 and
          all(tags[t] == 0 for t in used-{WATER,GRASS}) and
          all(passes[t]&15 == 15 for t in PERIMETER_TILES | {WATER}),
          "wrong Kanto terrain roles or water is walkable")
    dry = dry_cells(*SIZE,cells,passes)
    check(dry == by["."]|by["G"]|by["P"], "Kanto passes disagree with sealed terrain")
    return dry,verify_route(dry,by)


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
                 "dry_path_steps":distance, "grass":len(by["G"]), "water":len(by["A"]|by["M"]),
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
          not any(re.fullmatch(r"map0*7039\.rxdata",f.name,re.IGNORECASE)
                  for f in (game/"Data").iterdir()), "collision for 7039 or missing Kanto map")
    pid = loads(safe_file(game,"Data/Map276.rxdata",4_000_000)).attrs["@tileset_id"]
    catalog = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0 < pid < len(catalog) and
          catalog[pid] is not None and catalog[pid].name == "RPG::Tileset","unknown Kanto palette")
    pal = catalog[pid].attrs
    name = pal["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES, "unapproved graphic path")
    raw,receipt = frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/"Map7039.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"rolling-fields-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_rolling_fields.py <Kanto MapID Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_rolling_fields_layout.json").read_bytes())),indent=2))
