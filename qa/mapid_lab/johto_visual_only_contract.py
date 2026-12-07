"""Validate a Johto visual-only map edit without loading game runtime or saves."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from server.ruby_marshal import RubyData, RubyObject, loads

MAP_NAME = re.compile(r"Map(1[0-9]{3})\.rxdata", re.ASCII)
MAX_BLOB = 8 * 1024 * 1024

def need(ok, message):
    if not ok:
        raise ValueError(message)

def read_blob(path):
    need(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= MAX_BLOB,
         "input must be a bounded regular map file")
    return path.read_bytes()

def grid(item, width, height):
    need(isinstance(item, RubyData) and item.name == "Table" and len(item.data) >= 20,
         "expected a real RMXP tile Table")
    dim, x, y, z, count = struct.unpack_from("<5I", item.data)
    need((dim, x, y, z) == (3, width, height, 3) and count == width * height * 3 and
         len(item.data) == 20 + count * 2, "grid does not match map shape")
    return tuple(v for (v,) in struct.iter_unpack("<H", item.data[20:]))

# Authored MapID Windows opening, not the older Blue Story preview.
JV01 = {
    1002: ((13, 34), (5, 21), (5, 22), (13, 33), (13, 35), (13, 36)),
    1074: ((10, 11), (10, 4), (7, 7), (9, 12)),
}
VISUAL_STATIC_FIRST = 384

def tile_signatures(palettes, tileset_id):
    need(type(palettes) is list and type(tileset_id) is int and
         0 < tileset_id < len(palettes), "missing native tileset slot")
    palette = palettes[tileset_id]
    need(isinstance(palette, RubyObject) and palette.name == "RPG::Tileset" and
         palette.attrs.get("@id") == tileset_id, "native tileset identity differs")

    def vector(value):
        need(isinstance(value, RubyData) and value.name == "Table" and len(value.data) >= 20,
             "missing native tile behavior table")
        dim, x, y, z, count = struct.unpack_from("<5I", value.data)
        need(dim == 1 and y == z == 1 and x == count and
             VISUAL_STATIC_FIRST < count <= 65536 and len(value.data) == 20 + count * 2,
             "invalid one-dimensional tile behavior table")
        return tuple(v for (v,) in struct.iter_unpack("<H", value.data[20:]))

    directions, priorities, tags = (vector(palette.attrs.get(name)) for name in
                                    ("@passages", "@priorities", "@terrain_tags"))
    need(len(directions) == len(priorities) == len(tags), "native tile table lengths differ")
    return tuple(zip(directions, priorities, tags))

def compare(before, after, preserve=(), *, palettes=None):
    need(all(isinstance(obj, RubyObject) and obj.name == "RPG::Map" for obj in (before, after)),
         "expected two RPG::Map instances")
    old, new = before.attrs, after.attrs
    metadata = lambda attrs: {k:v for k,v in attrs.items() if k != "@data"}
    need(metadata(old) == metadata(new),
         "visual-only edit changed nonvisual data (events, dimensions, palette, audio, or encounters)")
    w, h = old.get("@width"), old.get("@height")
    need(type(w) is int and type(h) is int and 1 <= w <= 500 and 1 <= h <= 500,
         "map dimensions are invalid")
    events = old.get("@events")
    need(isinstance(events, dict), "map events are missing")
    protection = set(preserve)
    for number, event in events.items():
        need(isinstance(event, RubyObject) and event.name == "RPG::Event" and
             event.attrs.get("@id") == number, "invalid event identity")
        protection.add((event.attrs.get("@x"), event.attrs.get("@y")))
    need(all(type(x) is int and type(y) is int and 0 <= x < w and 0 <= y < h
             for x,y in protection), "protected tile outside map")
    old_tiles, new_tiles = (grid(attrs.get("@data"), w, h) for attrs in (old, new))
    signatures = None
    changes = Counter()
    cells = set()
    for index, (a,b) in enumerate(zip(old_tiles, new_tiles)):
        if a == b:
            continue
        layer, pos = divmod(index, w*h)
        point = (pos % w, pos // w)
        need(point not in protection, f"visual edit touched protected tile {point}")
        if signatures is None:
            signatures = tile_signatures(palettes, old.get("@tileset_id"))
        need(VISUAL_STATIC_FIRST <= min(a,b) and max(a,b) < len(signatures),
             f"only mapped regular tile replacements are supported at {point}")
        need(signatures[a] == signatures[b], f"tile behavior changed at {point}")
        changes[layer] += 1
        cells.add(point)
    return {"width": w, "height": h, "protected_cells": len(protection),
            "changed_cells": len(cells), "changed_tiles_by_layer": [changes[i] for i in range(3)],
            "native_tile_behavior_unchanged": True,
            "gameplay_tested": False, "visual_quality_approved": False}

def file_contract(before, after, protected, tilesets, before_sha256, tilesets_sha256):
    need(before.name == after.name and MAP_NAME.fullmatch(before.name) is not None,
         "map name or Johto identity differs")
    map_id = int(MAP_NAME.fullmatch(before.name)[1])
    need(map_id in JV01, "map is not in the verified JV01 opening")
    need(before.resolve() != after.resolve(), "before and after must be separate files")
    need(tilesets.name == "Tilesets.rxdata", "expected native Tilesets.rxdata")
    original = read_blob(before)
    native_tilesets = read_blob(tilesets)
    need(sha256(original).hexdigest() == before_sha256 and
         sha256(native_tilesets).hexdigest() == tilesets_sha256, "baseline or native palette SHA-256 differs")
    return {"map_id": map_id, "before_sha256": before_sha256, "tilesets_sha256": tilesets_sha256,
            **compare(loads(original), loads(read_blob(after)), (*protected, *JV01[map_id]),
                      palettes=loads(native_tilesets))}

class Contract(unittest.TestCase):
    def palette(self, *, mutation=None):
        entries = {}
        for name in ("@passages", "@priorities", "@terrain_tags"):
            values = [0] * 514
            if mutation == name:
                values[513] = 256 if name == "@passages" else 1
            entries[name] = RubyData("Table", struct.pack("<5I",1,514,1,1,514) + struct.pack("<514H",*values))
        return [None]*27 + [RubyObject("RPG::Tileset", {"@id":27, **entries})]

    def example(self, change=None, tile=513, **metadata):
        pieces = [512] * 36
        if change is not None:
            pieces[change] = tile
        table = RubyData("Table", struct.pack("<5I",3,4,3,3,36) + struct.pack("<36H",*pieces))
        event = RubyObject("RPG::Event", {"@id":1,"@x":1,"@y":2})
        return RubyObject("RPG::Map", {"@width":4, "@height":3, "@tileset_id":27,
                                       "@events":{1:event}, "@autoplay_bgm":False,
                                       "@data":table, **metadata})

    def test_accept_cosmetic_layer_only(self):
        r = compare(self.example(),self.example(13),[(0,0)],palettes=self.palette())
        self.assertEqual((r["protected_cells"],r["changed_cells"],r["changed_tiles_by_layer"]),
                         (2,1,[0,1,0]))
        self.assertFalse(r["gameplay_tested"])

    def test_refuse_direction_special_bits_priority_and_terrain_changes(self):
        for field in ("@passages","@priorities","@terrain_tags"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,"tile behavior"):
                compare(self.example(),self.example(13),palettes=self.palette(mutation=field))

    def test_refuse_autotile_empty_and_unmapped_replacements(self):
        for tile in (0,48,514):
            with self.subTest(tile=tile), self.assertRaisesRegex(ValueError,"mapped regular"):
                compare(self.example(),self.example(13,tile=tile),palettes=self.palette())

    def test_refuse_unproven_palette_on_tile_change(self):
        with self.assertRaisesRegex(ValueError,"missing native tileset"):
            compare(self.example(),self.example(13))
        bad = self.palette()
        bad[27].attrs["@id"] = 28
        with self.assertRaisesRegex(ValueError,"identity differs"):
            compare(self.example(),self.example(13),palettes=bad)

    def test_refuse_event_or_entry_changes(self):
        for index, points in ((9,[]),(24,[(0,0)])):
            with self.subTest(index=index), self.assertRaisesRegex(ValueError,"protected tile"):
                compare(self.example(), self.example(index), points)

    def test_refuse_metadata_changes(self):
        for key, value in (("@autoplay_bgm",True),("@width",5),("@tileset_id",33),("@events",{})):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"nonvisual"):
                compare(self.example(), self.example(**{key:value}))

    def test_reject_invalid_grid_and_coordinate(self):
        with self.assertRaisesRegex(ValueError,"grid"):
            compare(self.example(),self.example(**{"@data":RubyData("Table",bytes(20))}))
        with self.assertRaisesRegex(ValueError,"outside"):
            compare(self.example(),self.example(),[(4,0)])

    def test_keep_identical_map_as_no_change(self):
        self.assertEqual(compare(self.example(),self.example())["changed_cells"],0)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--tilesets", type=Path)
    parser.add_argument("--before-sha256")
    parser.add_argument("--tilesets-sha256")
    parser.add_argument("--protect", nargs=2, type=int, action="append", default=[])
    parser.add_argument("before", type=Path, nargs="?")
    parser.add_argument("after", type=Path, nargs="?")
    a = parser.parse_args()
    if a.self_test and a.before is None and a.after is None:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Contract)
        outcome = unittest.TextTestRunner(verbosity=2).run(suite)
        if not outcome.wasSuccessful() or outcome.testsRun != 8:
            raise SystemExit(1)
        print("JOHTO_VISUAL_ONLY_CONTRACT_OK cases=8 playable=false files_written=0")
    elif not a.self_test and a.before and a.after and a.tilesets and all(
            re.fullmatch(r"[a-f0-9]{64}", s or "") for s in (a.before_sha256,a.tilesets_sha256)):
        print(json.dumps(file_contract(a.before,a.after,a.protect,a.tilesets,a.before_sha256,a.tilesets_sha256), sort_keys=True))
    else:
        parser.error("provide both maps, the native --tilesets and both SHA-256 values, or --self-test")
