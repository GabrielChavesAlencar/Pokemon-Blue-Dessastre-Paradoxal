"""Prove the three authored Striaton gym states with Kanto source tiles; no installation."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys

from PIL import Image
from source_inventory import loads, require
from author_sinnoh_playable_j10 import build_rxdata
from compile_sinnoh_playable_j04 import passability_table
from un02_route2_passability import native_walkable, tile_path
from un03_kanto_palette_inventory import PREFIX, TILESET_TABLE_SHA, main as validate_archive
from un03_kanto_corridor_draft import choose_id
from un03_striaton_gym_floorplan import (
    ENTRY, GUIDE_TALK, HEIGHT, LEADER_TALK, PLATE_TYPES, ROOMS, WIDTH, tile_open, walk,
)

GYM_SLOT = 14
GYM_SHA = "25fafd19dcc67a3e78b9a144cbab5a3322fb49dbc78f42260de473c0b1502b52"
# Candidate swatches only; art direction is not inferred from these colors.
ROLES = (
    ("floor", (164, 151, 110), False, .95),
    ("wall", (131, 119, 98), True, .50),
    ("curtain", (142, 78, 94), True, .50),
    ("fire_plate", (193, 81, 52), False, .80),
    ("water_plate", (65, 130, 188), False, .80),
    ("grass_plate", (81, 146, 76), False, .80),
)


def build_cases(table, png, donor, *, detached_output=None):
    art = Image.open(BytesIO(png)).convert("RGBA")
    tile = table[GYM_SLOT]
    require(tile.attrs["@tileset_name"] in ("Gyms interior", b"Gyms interior") and
            not any(tile.attrs["@autotile_names"]) and art.size == (256, 4608), "wrong gym binding")
    require(donor.attrs["@tileset_id"] == GYM_SLOT, "Pewter gym binding differs")
    raw_cells = donor.attrs["@data"].data
    require(len(raw_cells) >= 20 and (len(raw_cells)-20) % 2 == 0, "invalid donor table")
    # Read observed IDs, not their coordinates, rooms, encounters, or events.
    seen = Counter(struct.unpack_from(f"<{(len(raw_cells)-20)//2}H", raw_cells, 20))
    p = passability_table(tile.attrs["@passages"])
    z = passability_table(tile.attrs["@priorities"])
    candidates = Counter({n: count for n, count in seen.items() if n < len(z) and z[n] == 0})
    chosen, records = {}, {}
    for role in ROLES:
        label = role[0]
        chosen[label], records[label] = choose_id(art, p, z, candidates, 0, role, set(chosen.values()))

    points = [(x, y) for y in range(HEIGHT) for x in range(WIDTH)]
    boundary = {c for c in points if c[0] in (0,WIDTH-1) or c[1] in (0,HEIGHT-1)}
    plate_at = {c: chosen[k.lower()+"_plate"] for room in ROOMS for k, c in zip(PLATE_TYPES, room.plates)}
    gates = {room.gate for room in ROOMS}
    results = {}
    for solved in range(len(ROOMS)+1):
        mask = [tile_open(c, solved) for c in points]
        floor = [plate_at.get(c, chosen["floor"]) for c in points]
        barriers = [0 if open_ else chosen["curtain" if c in gates else "wall"]
                    for c, open_ in zip(points, mask)]
        raw = build_rxdata({"width": WIDTH, "height": HEIGHT, "tileset_id": GYM_SLOT,
                            "layers": [floor, barriers, [0]*len(points)]}, png)
        world = loads(raw)
        require(not world.attrs["@events"] and not world.attrs["@encounter_list"],
                "gym specimen must remain event-free")
        require(all(native_walkable(world, table, c) == open_ for c,open_ in zip(points,mask)),
                f"tile collision differs in curtain state {solved}")
        require(not any(native_walkable(world,table,c) for c in boundary), "gym perimeter opened")
        # The next set of plates must be accessible in BW1 order, not from another room.
        targets = [GUIDE_TALK, LEADER_TALK, *(c for room in ROOMS for c in room.plates)]
        distances = {}
        for c in targets:
            steps = walk(ENTRY,c,solved)
            require(tile_path(world,table,ENTRY,c) == steps == tile_path(world,table,c,ENTRY),
                    f"broken entry/return to {c} in curtain state {solved}")
            distances[f"{c[0]},{c[1]}"] = steps
        expected_rooms = [True, solved >= 1]
        require([all(distances[f"{x},{y}"] is not None for x,y in r.plates) for r in ROOMS] == expected_rooms,
                "plates accessible out of order")
        end = distances[f"{LEADER_TALK[0]},{LEADER_TALK[1]}"]
        require(end == (24 if solved == 2 else None), "leader not gated by both curtains")
        results[str(solved)] = {"entry_to_guide_leader_and_plates": distances,
                                "leader_return": end, "sealed_border": True,
                                "cells_matching": len(points)}
        if detached_output is not None:
            detached_output[str(solved)] = (raw,mask,ENTRY,LEADER_TALK,set(),end)
    return {"states": results, "tiles": records, "source_slot": GYM_SLOT,
            "png_sha256": GYM_SHA, "cells_checked": len(points)*len(results),
            "archive_images_emitted": 0, "native_tested": False, "visual_approval": False,
            "map_ids_allocated": 0, "mounted_maps": 0, "events": 0, "published": False}


def source_cases(archive, *, detached_output=None):
    validate_archive(archive)
    def member(path, limit):
        raw = subprocess.check_output(["7z", "x", "-so", str(archive), PREFIX+path],
                                      stderr=subprocess.PIPE, timeout=35)
        require(0 < len(raw) <= limit, "missing/oversized archive member "+path)
        return raw
    table = member("Data/Tilesets.rxdata", 150000)
    png = member("Graphics/Tilesets/Gyms interior.png", 4000000)
    require(sha256(table).hexdigest() == TILESET_TABLE_SHA and sha256(png).hexdigest() == GYM_SHA,
            "pinned gym source differs")
    donor = loads(member("Data/Map028.rxdata", 550000))
    require(donor.name == "RPG::Map", "invalid source format")
    table = loads(table)
    return build_cases(table, png, donor, detached_output=detached_output), table[GYM_SLOT]


if __name__ == "__main__":
    result, _ = source_cases(Path(sys.argv[1]).resolve(strict=True))
    print("UNOVA_UN03_KANTO_GYM_CURTAINS_SOURCE_ONLY", json.dumps(result, sort_keys=True))
