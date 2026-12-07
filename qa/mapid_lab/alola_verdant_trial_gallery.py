"""Author and verify the unmounted Verdant Cavern dry trial gallery."""
import argparse
from collections import deque
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from alola_verdant_trial_source_contract import read_plan
from galar_mine01 import ATLAS_SHA, TABLE_SHA
from galar_postwick_pilot import HERE, dry_cells, loads, map_bytes, safe_file, table_values

MID, KEY = 6032, "alola:usum:verdant_cavern"
SCHEMA, SIZE = "blue-alola-verdant-interior-source-v1", (44, 32)
LAYOUT = HERE / "alola_verdant_trial_gallery_layout.json"
SOURCE_MAP_HASH = "3635a0df3a4cc790e859ee36055cd175e757a95dca9153dc028b19e45187144d"
LANDMARKS = {"ilima_forecourt": (22,27), "den_first": (11,24), "den_second": (34,22),
             "team_skull_space": (25,21), "den_final": (34,6)}
FACES = {"den_first": (11,23), "den_second": (34,21), "den_final": (34,5)}
CAPS = {"route_2": {"edge":[22,31], "approach":[22,30]}, "totem_den": {"edge":[24,0], "approach":[24,1]}}
BRIDGE = {(x,y) for x in range(22,25) for y in range(15,18)}
TILES = {"B":494, "W":505, "D":557, "O":565, ".":610, "X":539}
ROLES = {494:(15,0,0), 505:(15,0,4), 557:(15,0,0), 565:(15,0,0), 610:(0,0,0), 539:(0,0,0)}


def need(ok, problem):
    if not ok:
        raise ValueError(problem)


def distances(origin, tiles):
    need(origin in tiles, "start is not dry")
    q = deque([origin])
    seen = {origin: 0}
    while q:
        x, y = q.popleft()
        for dx, dy in ((1,0), (-1,0), (0,1), (0,-1)):
            p = x+dx, y+dy
            if p in tiles and p not in seen:
                seen[p] = seen[(x,y)] + 1
                q.append(p)
    return seen


def geometry(doc):
    w, h = SIZE
    need((doc["schema"], doc["key"], doc["reference_id"], tuple(doc["size"])) == (SCHEMA, KEY, MID, SIZE),
         "wrong cave reservation or authored identity")
    marks = {k:tuple(v) for k,v in doc["landmarks"].items()}
    faces = {k:tuple(v) for k,v in doc["faces"].items()}
    need(marks == LANDMARKS and faces == FACES and doc["caps"] == CAPS, "changed approved landmarks or caps")
    rows = doc["rows"]
    need(len(rows) == h and all(len(row) == w and set(row) <= TILES.keys() for row in rows), "invalid rectangular map")
    pts = {g:{(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c == g} for g in TILES}
    rim = {(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    need(pts["B"] == rim and all(tuple(c["edge"]) in rim for c in CAPS.values()), "all borders must be sealed")
    need(pts["D"] == set(faces.values()) and all((marks[k][0], marks[k][1]-1) == p for k,p in faces.items()),
         "exactly three separate north-facing dens required")
    need(pts["X"] == BRIDGE, "bridge role drift")
    dry = pts["."] | pts["X"]
    start, end = (tuple(CAPS[k]["approach"]) for k in ("route_2","totem_den"))
    all_steps = distances(start, dry)
    need(set(dry) == set(all_steps) and set(marks.values()) | {end} <= dry, "dry alcove or approach disconnected")
    lower = distances(start, dry - BRIDGE)
    need(end not in lower and marks["den_final"] not in lower and
         all(marks[k] in lower for k in ("ilima_forecourt", "den_first", "den_second", "team_skull_space")),
         "bridge bypass or inaccessible lower gallery")
    backward = distances(end, dry)
    need(all_steps[end] == backward[start], "route is not symmetric")
    distances_by_role = {key: all_steps[p] for key,p in marks.items()}
    cells = [TILES[c] for row in rows for c in row] + [0] * (2*w*h)
    return cells, dry, all_steps[end], distances_by_role


def verified_native_tables(root):
    root = root.resolve(strict=True)
    map36 = safe_file(root, "Data/Map036.rxdata", 2_000_000)
    need(sha256(map36).hexdigest() == SOURCE_MAP_HASH, "wrong native Mt. Moon source map")
    source = loads(map36)
    need(source.name == "RPG::Map" and source.attrs["@tileset_id"] == 6, "wrong Kanto Caves slot")
    sheet = loads(safe_file(root, "Data/Tilesets.rxdata", 8_000_000))[6]
    need(sheet.name == "RPG::Tileset" and sheet.attrs["@id"] == 6 and sheet.attrs["@tileset_name"] == b"Caves",
         "wrong Kanto Caves identity")
    atlas = safe_file(root, "Graphics/Tilesets/Caves.png", 95_424)
    need(len(atlas) == 95_424 and sha256(atlas).hexdigest() == ATLAS_SHA and atlas[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
         and struct.unpack_from(">II", atlas, 16) == (256,6368), "Kanto Caves atlas bytes changed")
    palette = []
    for k, digest in TABLE_SHA.items():
        table = sheet.attrs[k]
        need(sha256(table.data).hexdigest() == digest, "Kanto collision tables differ")
        palette.append(table_values(table)[1])
    return palette


def compile_preview(doc, verified_tables=None):
    cells, dry, crossing, stops = geometry(doc)
    if verified_tables is not None:
        passages, priorities, tags = verified_tables
        need(set(cells) - {0} == set(ROLES) and
             all((passages[i], priorities[i], tags[i]) == val for i,val in ROLES.items()),
             "floor, bridge or blocking role differs from Kanto")
        need(dry_cells(*SIZE, cells, passages) == dry, "engine tile masks disagree with authored walkable set")
    raw = map_bytes(*SIZE, cells, 6)
    m = loads(raw)
    a = m.attrs
    need(m.name == "RPG::Map" and (a["@width"], a["@height"]) == SIZE and a["@tileset_id"] == 6 and
         table_values(a["@data"])[1] == tuple(cells) and a["@events"] == {} and a["@encounter_list"] == [] and
         not a["@autoplay_bgm"] and not a["@autoplay_bgs"], "serialized geometry or sealed gameplay differs")
    return {
        "catalog_reference": MID, "map_id_allocated": False, "installed": False, "native": False,
        "size": SIZE, "dry": len(dry), "to_totem_threshold_steps_roundtrip": [crossing, crossing],
        "landmarks": stops, "den_pockets": 3, "bridge_cells": len(BRIDGE), "sealed_caps": len(CAPS),
        "cells_with_verified_palette": SIZE[0]*SIZE[1] if verified_tables is not None else 0,
        "events": 0, "transfers": 0, "rewards": 0, "files_written": 0, "sha256": sha256(raw).hexdigest(),
    }


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(LAYOUT.read_text(encoding="utf-8"))

    def change(self, pos, value):
        x,y = pos
        rows = self.doc["rows"]
        rows[y] = rows[y][:x] + value + rows[y][x+1:]

    def test_all_three_dens_and_immutability(self):
        before = deepcopy(self.doc)
        got = compile_preview(self.doc)
        self.assertEqual(self.doc, before)
        self.assertEqual((got["den_pockets"],got["sealed_caps"],got["events"]),(3,2,0))
        self.assertEqual(*got["to_totem_threshold_steps_roundtrip"])

    def test_refuse_new_bypass(self):
        self.change((25,16), ".")
        with self.assertRaisesRegex(ValueError, "bridge bypass"):
            compile_preview(self.doc)

    def test_refuse_any_border_opening(self):
        for cap in CAPS.values():
            with self.subTest(cap=cap):
                self.doc = json.loads(LAYOUT.read_text(encoding="utf-8"))
                self.change(cap["edge"], ".")
                with self.assertRaisesRegex(ValueError, "borders"):
                    compile_preview(self.doc)

    def test_refuse_blocked_local_den(self):
        self.change(LANDMARKS["den_first"], "W")
        with self.assertRaisesRegex(ValueError, "disconnected"):
            compile_preview(self.doc)

    def test_refuse_wrong_palette(self):
        fake = [[0]*611 for _ in range(3)]
        with self.assertRaisesRegex(ValueError, "differs from Kanto"):
            compile_preview(self.doc, fake)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frlg", type=Path)
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    read_plan()     # real reservation and edition/sequence receipt, never an activator
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(GeometryTests)).wasSuccessful():
        raise SystemExit(1)
    doc = json.loads(LAYOUT.read_text(encoding="utf-8"))
    tables = verified_native_tables(args.frlg) if args.frlg else None
    print("MAPID_ALOLA_VERDANT_DRY_GALLERY_OK " + json.dumps(compile_preview(doc, tables), sort_keys=True))
