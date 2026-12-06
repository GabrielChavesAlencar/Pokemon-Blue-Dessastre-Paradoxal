"""Author only the Postwick terrain pilot as a scratch RPG Maker XP map.

No existing map geometry, events, trainers, warps, saves, or artwork are copied.
The Kanto donor map verifies tile membership and names its already mounted palette.
"""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]
from server.ruby_marshal import RubyData, RubyObject, loads  # noqa: E402
from stage import serialize  # noqa: E402

MAP_ID = 7000
KEY = "galar:swsh:postwick"
KANTO_MAP_ID = 276  # MapID Lab Pallet Town (original FRLG source Map005)
PNG_SIZE = 329549
PNG_SHA = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
TABLE_SHA = {
    "@passages": "fba350b07b115503e7a5854d01a91e465d8a64bea88e2a5a8863ca63db1da12c",
    "@priorities": "573b6c86b6e50f949799793fe35ce164d375be4758b53b42e508fa3e15c5f693",
    "@terrain_tags": "a4bccaa361437546042ada2f95e4ada614c50c60f024f558b5155dd3ba1727e9",
}
PILOT_SCHEMA = "blue-mapid-galar-postwick-pilot-v1"
SHEET_NAMES = {"Outside", "FRLG_Preview_Outside", "FRLG_Pilot_Outside", "BlueLab_kanto_Outside"}
DIFFS = ((-1, 0), (1, 0), (0, -1), (0, 1))
PLAYER = ("abcde", "fghij", "klmno", "pqrst", "uvwxy")
HOP = ("12345", "GHIJK", "LMNOQ", "RSTUV", "WXYZz")
FACADE = dict(zip("".join(PLAYER + HOP),
                  [tile for roof in (1960, 1920) for y in range(5)
                   for tile in range(roof + 8*y, roof + 8*y + 5)], strict=True))
# The authenticated sheet supplies these variants even where the Pallet donor
# does not happen to use them. They are not newly imported assets.
EXTRA_TILES = {FACADE[s] for s in "".join(HOP)} | {481, 482, 483, 489, 490, 491, 497, 498, 499, 1665, 1668}
PERIMETER_TILES = {808, 809, 1665, 1668}
ANCHORS = {"spawn", "player_house", "hop_house", "training_court", "route_1_approach",
           "slumbering_weald_approach"}


def check(ok, problem):
    if not ok:
        raise ValueError(problem)


def obj(class_name, **attrs):
    return RubyObject(class_name, {f"@{k}": v for k, v in attrs.items()})


def safe_file(game, relative, cap):
    p = game
    for name in relative.split("/"):
        p /= name
        info = p.lstat()
        check(not stat.S_ISLNK(info.st_mode) and not (getattr(info, "st_file_attributes", 0) & 0x400),
              "unexpected symlink or reparse point: " + relative)
    check(p.is_file() and 0 < info.st_size <= cap, "unexpected input file: " + relative)
    return p.read_bytes()


def table_values(table):
    check(isinstance(table, RubyData) and table.name == "Table" and len(table.data) >= 20,
          "invalid RMXP Table header")
    rank, w, h, depth, count = struct.unpack_from("<5I", table.data)
    check(rank in (1, 3) and w * h * depth == count and len(table.data) == 20 + count * 2,
          "invalid RMXP Table dimensions")
    return (rank, w, h, depth), struct.unpack_from(f"<{count}H", table.data, 20)


def validate_id(registry, candidate):
    records = registry["maps"]
    match = records.get(KEY, {})
    check(registry.get("schema") == "blue-mapid-lab-extended-v1" and match.get("owner") == "galar"
          and match.get("id") == MAP_ID and match.get("state") == "reserved"
          and [k for k, v in records.items() if v.get("id") == MAP_ID] == [KEY],
          "Postwick is not the exclusive reserved owner of Map7000")
    rows = [m for m in candidate["maps"] if m.get("id") == MAP_ID or m.get("key") == KEY]
    check(candidate.get("owner") == "galar" and len(rows) == 1 and
          rows[0] == {"key": KEY, "name": "Postwick", "source_code": "C01",
                      "id": MAP_ID, "state": "reference_only"},
          "Galar candidate lost the original Postwick reservation")


def terrain(layout):
    check((layout["schema"], layout["key"], layout["map_id"], layout["palette"]) ==
          (PILOT_SCHEMA, KEY, MAP_ID, "Kanto FRLG Outside"), "wrong map identity")
    rows = layout["rows"]
    w, h = layout["size"]
    check((w, h) == (36, 26) and len(rows) == h and
          all(len(row) == w and set(row) <= set(".BPCF") | FACADE.keys() for row in rows),
          "wrong Postwick grid")
    cap = {k: tuple(v) for k, v in layout["blocked_caps"].items()}
    anchors = {k: tuple(v) for k, v in layout["anchor_points"].items()}
    check(set(anchors) == ANCHORS and len(set(anchors.values())) == len(ANCHORS), "bad landmarks")
    check(cap == {"route_1": (25, 0), "slumbering_weald": (0, 18)}
          and anchors["route_1_approach"] == (25, 1)
          and anchors["slumbering_weald_approach"] == (1, 18), "wrong exit orientation")
    for i in range(5):
        check(rows[7+i][7:12] == PLAYER[i] and rows[8+i][21:26] == HOP[i], "wrong house facade")
    check(sum(ch in FACADE for row in rows for ch in row) == 50, "unexpected extra facades")
    check(sum(row.count("F") for row in rows) >= 20, "missing rural fencing")
    check(all(row[0] == row[-1] == "B" for row in rows) and rows[0] == rows[-1] == "B"*w,
          "unsealed map edge")
    check(rows[19][23:32] == "C"*9, "missing Hop training court")
    for name, (x, y) in anchors.items():
        check(0 < x < w-1 and 0 < y < h-1 and rows[y][x] == ("C" if name == "training_court" else "P"),
              "anchor is outside the approach: " + name)

    cells = [0] * (w * h * 3)
    for y, row in enumerate(rows):
        for x, symbol in enumerate(row):
            i = y * w + x
            if symbol == "B":
                cells[i] = 808 + (x % 2)
            elif symbol == "P":
                # Same sheet's full dirt and shaped edges, not an image overlay.
                x_edge = -1 if row[x-1] != "P" else 1 if row[x+1] != "P" else 0
                y_edge = -1 if rows[y-1][x] != "P" else 1 if rows[y+1][x] != "P" else 0
                cells[i] = 490 + x_edge + 8*y_edge
            elif symbol == "C":
                cells[i] = 401  # Different paving for Hop's yard/training court.
            else:
                cells[i] = 385 + (x * 7 + y * 11) % 5
                if symbol == "F":
                    left = rows[y][x-1] == "F"
                    right = rows[y][x+1] == "F"
                    cells[i + w*h] = 1668 if left or right else 1665
                if symbol in FACADE:
                    cells[i + w * h] = FACADE[symbol]
    return w, h, cells, anchors, cap


def dry_cells(w, h, cells, passages):
    """Conservative static approximation, not a native movement proof."""
    possible = set()
    for y in range(h):
        for x in range(w):
            stack = [cells[x + y*w + z*w*h] for z in range(3)]
            flags = {passages[t] & 15 for t in stack if t}
            check(flags and not flags - {0, 15}, f"unsupported passage mask at {x},{y}")
            if 15 not in flags:
                possible.add((x, y))
    return possible


def reachable(start, cells):
    found = {start}
    todo = deque([start])
    while todo:
        x, y = todo.popleft()
        for dx, dy in DIFFS:
            cell = x+dx, y+dy
            if cell in cells and cell not in found:
                found.add(cell)
                todo.append(cell)
    return found


def map_bytes(w, h, cells, palette_id):
    def audio():
        return obj("RPG::AudioFile", name=b"", pitch=100, volume=100)
    raw = struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    return serialize(obj("RPG::Map", width=w, height=h, tileset_id=palette_id,
                         autoplay_bgm=False, bgm=audio(), autoplay_bgs=False, bgs=audio(),
                         encounter_list=[], encounter_step=30, events={}, data=RubyData("Table", raw)))


def stage(game, output, layout):
    game = game.resolve(strict=True)
    output = output.resolve()
    check(not output.exists() and output.parent.is_dir() and
          not output.is_relative_to(game) and not game.is_relative_to(output),
          "choose a new scratch directory outside the installed game")
    registry = json.loads((HERE / "extended_registry.json").read_bytes())
    candidate = json.loads((HERE / "galar_lab_candidate.json").read_bytes())
    validate_id(registry, candidate)
    infos = loads(safe_file(game, "Data/MapInfos.rxdata", 4_000_000))
    check(isinstance(infos, dict) and MAP_ID not in infos and KANTO_MAP_ID in infos
          and not any(re.fullmatch(r"map0*7000\.rxdata", f.name, re.IGNORECASE)
                      for f in (game / "Data").iterdir()),
          "Map7000 already exists or the expected Kanto donor is unmounted")
    kanto = loads(safe_file(game, "Data/Map276.rxdata", 4_000_000)).attrs
    catalog = loads(safe_file(game, "Data/Tilesets.rxdata", 8_000_000))
    palette_id = kanto["@tileset_id"]
    check(type(palette_id) is int and 0 < palette_id < len(catalog) and
          isinstance(catalog[palette_id], RubyObject) and catalog[palette_id].name == "RPG::Tileset", "Kanto donor has no valid tileset")
    palette = catalog[palette_id].attrs
    name = palette["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES and palette["@id"] == palette_id, "not the Kanto Outside palette")
    png = safe_file(game, f"Graphics/Tilesets/{name}.png", PNG_SIZE)
    check(len(png) == PNG_SIZE and sha256(png).hexdigest() == PNG_SHA and
          png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR",
          "the existing Outside image differs from the authenticated Kanto sheet")
    pw, ph = struct.unpack_from(">II", png, 16)
    check((pw, ph) == (256, 16064), "invalid Kanto atlas dimensions")
    check(all(sha256(palette[k].data).hexdigest() == expected for k, expected in TABLE_SHA.items()),
          "the installed Outside collision/priority/terrain tables differ from Kanto Role 5")
    _, donor = table_values(kanto["@data"])
    dims, passages = table_values(palette["@passages"])
    _, priorities = table_values(palette["@priorities"])
    w, h, cells, anchors, cap = terrain(layout)
    used = set(cells) - {0}
    check(dims[0] == 1 and used <= set(donor) | EXTRA_TILES and all(384 <= t < min(384 + ph//4,
          len(passages), len(priorities)) for t in used), "a tile was outside the verified Kanto tile selection")
    # Check native priority at the strip of perimeter cells as well as masks.
    # Any unexpected mask or priority on the topmost border tile aborts staging.
    check(all(passages[t] & 15 == 15 for t in PERIMETER_TILES), "Kanto border no longer blocks passage")
    check(all(priorities[cells[y*w+x]] == 0 for x, y in anchors.values()),
          "unexpected tile priority under an approach")
    walk = dry_cells(w, h, cells, passages)
    check(set(anchors.values()) <= walk and not (set(cap.values()) & walk)
          and reachable(anchors["spawn"], walk) == walk,
          "landmarks disconnected or a future exit is open")
    raw = map_bytes(w, h, cells, palette_id)
    # Emit a separate map preview, not a rewrite of the source index or palette.
    receipt = {"map_id": MAP_ID, "key": KEY, "size": [w, h], "tileset_id": palette_id,
               "source_palette_sha256": PNG_SHA, "map_sha256": sha256(raw).hexdigest(),
               "walkable_static_cells": len(walk), "existing_tiles": len(used), "events": 0,
               "state": "scratch_authored_terrain_not_native_tested_not_integrated"}
    output.mkdir(exist_ok=False)
    try:
        with (output / "Map7000.rxdata").open("xb") as f:
            f.write(raw)
        with (output / "postwick-receipt.json").open("x", encoding="utf-8") as f:
            f.write(json.dumps(receipt, indent=2) + "\n")
    except OSError:
        for name in ("Map7000.rxdata", "postwick-receipt.json"):
            (output / name).unlink(missing_ok=True)
        output.rmdir()
        raise
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_postwick_pilot.py <MapID-Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]), Path(sys.argv[2]),
                          json.loads((HERE / "galar_postwick_layout.json").read_bytes())), indent=2))
