"""Author the isolated Galar Route 1 terrain using the installed Kanto Outside atlas."""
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

MAP_ID = 7011
OWNER_KEY = "galar:swsh:route_01"
PORTS = {"south": {"to": 7000, "cell": [14,24], "cap": [14,25]},
         "north": {"to": 7001, "cell": [17,1], "cap": [17,0]}}
EXPECTED_SIZE = (30,26)


def validate_ids(registry, candidate):
    all_maps = registry["maps"]
    check(registry.get("schema") == "blue-mapid-lab-extended-v1" and candidate.get("owner") == "galar",
          "unexpected Galar registry schema/owner")
    expected = {MAP_ID: OWNER_KEY, 7000: "galar:swsh:postwick", 7001: "galar:swsh:wedgehurst"}
    recipes = candidate["maps"]
    for mid, key in expected.items():
        one = all_maps.get(key, {})
        rows = [row for row in recipes if row["id"] == mid or row["key"] == key]
        check(one.get("id") == mid and one.get("owner") == "galar" and one.get("state") == "reserved"
              and [k for k,v in all_maps.items() if v.get("id") == mid] == [key]
              and len(rows) == 1 and rows[0]["id"] == mid and rows[0]["key"] == key,
              f"unexpected owner, state or collision for {mid}")
    row = next(m for m in recipes if m["key"] == OWNER_KEY)
    check(row["state"] == "reference_only" and row["source_code"] == "R01", "unexpected Route 1 case")


def layout_cells(doc):
    rows = doc["rows"]
    width,height = doc["size"]
    check(doc["schema"] == "blue-mapid-galar-route01-layout-v1" and doc["id"] == MAP_ID
          and doc["key"] == OWNER_KEY and doc["approaches"] == PORTS
          and (width,height) == EXPECTED_SIZE and len(rows) == height
          and all(len(row) == width and set(row) <= set(".BGFP") for row in rows),
          "invalid Galar Route 1 layout")
    check(rows[0] == rows[-1] == "B"*width and all(r[0] == r[-1] == "B" for r in rows),
          "a Route 1 border is not sealed")
    check(sum(r.count("G") for r in rows) >= 120 and sum(r.count("F") for r in rows) >= 24,
          "missing rural tall grass or fences")
    size = width*height
    grid = [0]*(size*3)
    path, grass, border = set(), set(), set()
    for y,row in enumerate(rows):
        for x,s in enumerate(row):
            i = y*width+x
            if s == "B":
                grid[i] = 808+x%2
                border.add((x,y))
            elif s == "P":
                xx = -1 if row[x-1] != "P" else 1 if row[x+1] != "P" else 0
                yy = -1 if rows[y-1][x] != "P" else 1 if rows[y+1][x] != "P" else 0
                grid[i] = 490+xx+8*yy
                path.add((x,y))
            else:
                grid[i] = 385 + (3*x+7*y)%5
                if s == "F":
                    grid[i+size] = 1668 if row[x-1] == "F" or row[x+1] == "F" else 1665
                    border.add((x,y))
                elif s == "G":
                    grid[i+size] = 390 + (x+y)%2
                    grass.add((x,y))
    south,north = (tuple(PORTS[p]["cell"]) for p in ("south","north"))
    check(south in path and north in path and reachable(south,path) == path,
          "the first path must reach both approaches without touching tall grass")
    check(all(tuple(v["cap"]) in border for v in PORTS.values()), "a future exit is open")
    return width,height,grid,path,grass,border


def stage(game, output, doc):
    game = game.resolve(strict=True)
    output = output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(game)
          and not game.is_relative_to(output), "choose a new scratch directory outside the game")
    validate_ids(*(json.loads((HERE / f).read_bytes())
                   for f in ("extended_registry.json","galar_lab_candidate.json")))
    index = loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(KANTO_MAP_ID in index and MAP_ID not in index and not any(
        re.fullmatch(r"map0*7011\.rxdata", p.name, re.IGNORECASE) for p in (game/"Data").iterdir()),
        "missing Pallet or conflicting Route 1 map file")
    kanto = loads(safe_file(game,"Data/Map276.rxdata",4_000_000))
    palette_id = kanto.attrs["@tileset_id"]
    catalog = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(palette_id) is int and 0 < palette_id < len(catalog) and
          catalog[palette_id] is not None and catalog[palette_id].name == "RPG::Tileset",
          "invalid Kanto palette slot")
    pal = catalog[palette_id].attrs
    name = pal["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES and pal["@id"] == palette_id, "expected the existing Kanto Outside palette")
    png = safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE)
    check(len(png) == PNG_SIZE and sha256(png).hexdigest() == PNG_SHA and
          png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR" and
          struct.unpack_from(">II",png,16) == (256,16064) and
          all(sha256(pal[table].data).hexdigest() == digest for table,digest in TABLE_SHA.items()),
          "Kanto atlas, passage, priority or terrain tag digest mismatch")
    w,h,tiles,path,grass,border = layout_cells(doc)
    _,passes = table_values(pal["@passages"])
    _,priority = table_values(pal["@priorities"])
    used = set(tiles)-{0}
    check(all(384 <= t < min(len(passes), len(priority), 384+16064//4) for t in used),
          "tile index outside the approved Kanto atlas")
    check(all(passes[t] & 15 == 15 for t in PERIMETER_TILES), "border tile became passable")
    passable = dry_cells(w,h,tiles,passes)
    check(path <= passable and not (border & passable), "the guided path or barriers fail static passage")
    raw = map_bytes(w,h,tiles,palette_id)
    receipt = {"map_id":MAP_ID, "key":OWNER_KEY, "size":[w,h], "source_palette_sha256":PNG_SHA,
               "map_sha256":sha256(raw).hexdigest(), "path_cells":len(path), "grass_cells":len(grass),
               "native":False, "events":0, "integrated":False}
    output.mkdir()
    with (output / "Map7011.rxdata").open("xb") as f:
        f.write(raw)
    with (output / "route01-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_route01.py <Kanto MapID Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_route01_layout.json").read_bytes())), indent=2))
