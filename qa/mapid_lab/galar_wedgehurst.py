"""Wedgehurst terrain-only pilot; reuse the game atlas, not the game of reference."""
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
from galar_route01 import validate_ids as check_opening_ids

KEY = "galar:swsh:wedgehurst"
MID = 7001
SIZE = (38,30)
MARKS = {"south_route01":[16,28], "north_route02":[19,1], "bridge":[16,19],
         "station":[11,12], "pokemon_center":[23,10], "sonia_lab":[31,17]}
CAPS = {"south_route01":[16,29], "north_route02":[19,0]}
WATER = 1072
# Explicit Kanto stamps. Stretch the center column of each 5-wide roof
# for bigger facades and substitute decorative windows for all doors.
RED = ((1960,1961,1962,1963,1964), (1968,1969,1970,1971,1972),
       (1976,1977,1978,1979,1980), (1984,1985,1986,1987,1988),
       (1992,1994,1994,1995,1996))
GOLD = ((1920,1921,1922,1923,1924), (1928,1929,1930,1931,1932),
        (1936,1937,1938,1939,1940), (1944,1945,1946,1947,1948),
        (1952,1953,1953,1955,1956))
BLUE = ((1965,1966,1966,1966,1967), (1973,1974,1974,1974,1975),
        (1981,1982,1982,1982,1983), RED[3], RED[4])
FACADE = {"T":(7,7,9,GOLD), "C":(21,4,5,RED), "L":(28,12,7,BLUE)}


def validate_ids(registry,candidate):
    check_opening_ids(registry,candidate)
    own = next(row for row in candidate["maps"] if row["key"] == KEY)
    check(own["state"] == "reference_only" and own["source_code"] == "C02",
          "unexpected Wedgehurst candidate class")
    records = registry["maps"]
    expected = {7012:"galar:swsh:route_02", 7023:"galar:swsh:wedgehurst_station",
                7024:"galar:swsh:sonia_lab"}
    for mid,key in expected.items():
        row = records.get(key,{})
        check(row.get("id") == mid and row.get("state") == "reserved"
              and row.get("owner") == "galar"
              and [k for k,v in records.items() if v.get("id") == mid] == [key],
              f"unreviewed destination or collision for {mid}")


def geometry(doc):
    check((doc["schema"],doc["key"],doc["map_id"]) ==
          ("blue-mapid-galar-wedgehurst-layout-v1",KEY,MID), "invalid Wedgehurst identity")
    w,h = doc["size"]
    rows = doc["rows"]
    check((w,h) == SIZE and len(rows) == h and
          all(len(row) == w and set(row) <= set(".BFPHRCTL") for row in rows),
          "invalid Wedgehurst grid")
    check(doc["marks"] == MARKS and doc["caps"] == CAPS, "Wedgehurst landmarks or caps changed")
    check(all(row[0] == row[-1] == "B" for row in rows) and rows[0] == rows[-1] == "B"*w,
          "a Wedgehurst border is not sealed")
    for letter,(x,y,width,_) in FACADE.items():
        check(all(rows[y+i][x:x+width] == letter*width for i in range(5))
              and sum(r.count(letter) for r in rows) == width*5, f"facade {letter} footprint moved")
    walk,bridge,water,barriers = (set() for _ in range(4))
    layer = w*h
    cells = [0]*(layer*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            i = y*w+x
            if c == "B":
                cells[i] = 808 + x%2
                barriers.add((x,y))
            elif c == "R":
                cells[i] = WATER
                water.add((x,y))
            elif c in "PH":
                # Existing light city stone and brown bridge deck. There is
                # no generated extra texture or vehicle implementation.
                cells[i] = 401 if c == "P" else 540
                walk.add((x,y))
                if c == "H":
                    bridge.add((x,y))
            else:
                cells[i] = 385 + (3*x+7*y)%5
                if c == "F":
                    cells[i+layer] = 1668 if row[x-1] == "F" or row[x+1] == "F" else 1665
                    barriers.add((x,y))
                elif c in FACADE:
                    xx,yy,width,art = FACADE[c]
                    off = x-xx
                    slot = off if off < 2 else 4-(width-1-off) if off >= width-2 else 2
                    cells[i+layer] = art[y-yy][slot]
                    if y == yy+4:
                        barriers.add((x,y))
    a = tuple(MARKS["south_route01"])
    b = tuple(MARKS["north_route02"])
    targets = {tuple(p) for p in MARKS.values()}
    check(targets <= walk and reachable(a,walk) == walk and b not in reachable(a,walk-bridge)
          and bridge == {(x,y) for x in range(15,18) for y in (19,20)},
          "a landmark or intended bridge crossing is missing")
    check(all(rows[y][x] in "BRH" for y in (19,20) for x in range(w)),
          "there is an authored dry bypass around the river")
    check(all(tuple(p) in barriers for p in CAPS.values()), "future cap not blocked")
    return w,h,cells,walk,bridge,water,barriers


def stage(game,output,doc):
    game = game.resolve(strict=True)
    output = output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(game)
          and not game.is_relative_to(output),"choose a new scratch directory outside the game")
    validate_ids(*(json.loads((HERE/f).read_bytes()) for f in ("extended_registry.json","galar_lab_candidate.json")))
    index = loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(KANTO_MAP_ID in index and MID not in index and not any(
        re.fullmatch(r"map0*7001\.rxdata",p.name,re.IGNORECASE) for p in (game/"Data").iterdir()),
        "missing Pallet or conflicting Wedgehurst map file")
    donor = loads(safe_file(game,"Data/Map276.rxdata",4_000_000))
    pid = donor.attrs["@tileset_id"]
    catalog = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0 < pid < len(catalog) and catalog[pid] is not None and
          catalog[pid].name == "RPG::Tileset", "invalid Kanto palette slot")
    pal = catalog[pid].attrs
    name = pal["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES and pal["@id"] == pid, "not the Kanto screen palette")
    png = safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE)
    check(len(png) == PNG_SIZE and sha256(png).hexdigest() == PNG_SHA and
          png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR" and
          struct.unpack_from(">II",png,16) == (256,16064) and
          all(sha256(pal[table].data).hexdigest() == digest for table,digest in TABLE_SHA.items()),
          "Kanto atlas, passage, priority or terrain mismatch")
    w,h,cells,path,bridge,water,barriers = geometry(doc)
    _,passages = table_values(pal["@passages"])
    _,tags = table_values(pal["@terrain_tags"])
    n = min(384 + 16064//4, len(passages), len(tags))
    check(all(384 <= t < n for t in set(cells)-{0}) and tags[WATER] == 6
          and all(passages[t] & 15 == 15 for t in PERIMETER_TILES),
          "tile geometry, solid border or Kanto water-tag mismatch")
    allowed = dry_cells(w,h,cells,passages)
    check(path <= allowed and not (barriers & allowed),
          "an approach, facade, edge or bridge is incompatible with source passage")
    raw = map_bytes(w,h,cells,pid)
    receipt = {"map_id":MID,"key":KEY,"footprints":len(FACADE),"size":[w,h],
               "path_cells":len(path),"bridge_cells":len(bridge),"water_cells":len(water),
               "map_sha256":sha256(raw).hexdigest(),"source_palette_sha256":PNG_SHA,
               "native":False,"integrated":False,"events":0}
    output.mkdir()
    with (output/"Map7001.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"wedgehurst-receipt.json").open("x",encoding="utf-8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_wedgehurst.py <Kanto MapID Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_wedgehurst_layout.json").read_bytes())),indent=2))
