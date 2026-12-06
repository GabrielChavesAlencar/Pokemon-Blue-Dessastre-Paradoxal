"""Validate a Johto visual-only map edit without loading game runtime or saves."""
import argparse
from collections import Counter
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

def read_map(path):
    need(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= MAX_BLOB,
         "input must be a bounded regular map file")
    return loads(path.read_bytes())

def grid(item, width, height):
    need(isinstance(item, RubyData) and item.name == "Table" and len(item.data) >= 20,
         "expected a real RMXP tile Table")
    dim, x, y, z, count = struct.unpack_from("<5I", item.data)
    need((dim, x, y, z) == (3, width, height, 3) and count == width * height * 3 and
         len(item.data) == 20 + count * 2, "grid does not match map shape")
    return tuple(v for (v,) in struct.iter_unpack("<H", item.data[20:]))

def compare(before, after, preserve=()):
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
    changes = Counter()
    cells = set()
    for index, (a,b) in enumerate(zip(old_tiles, new_tiles)):
        if a == b:
            continue
        layer, pos = divmod(index, w*h)
        point = (pos % w, pos // w)
        need(point not in protection, f"visual edit touched protected tile {point}")
        changes[layer] += 1
        cells.add(point)
    return {"width": w, "height": h, "protected_cells": len(protection),
            "changed_cells": len(cells), "changed_tiles_by_layer": [changes[i] for i in range(3)],
            "gameplay_tested": False, "visual_quality_approved": False}

def file_contract(before, after, protected):
    need(before.name == after.name and MAP_NAME.fullmatch(before.name) is not None,
         "map name or Johto identity differs")
    need(before.resolve() != after.resolve(), "before and after must be separate files")
    return {"map_id": int(MAP_NAME.fullmatch(before.name)[1]),
            **compare(read_map(before), read_map(after), protected)}

class Contract(unittest.TestCase):
    def example(self, change=None, **metadata):
        pieces = [0] * 36
        if change is not None:
            pieces[change] = 512
        table = RubyData("Table", struct.pack("<5I",3,4,3,3,36) + struct.pack("<36H",*pieces))
        event = RubyObject("RPG::Event", {"@id":1,"@x":1,"@y":2})
        return RubyObject("RPG::Map", {"@width":4, "@height":3, "@tileset_id":27,
                                       "@events":{1:event}, "@autoplay_bgm":False,
                                       "@data":table, **metadata})

    def test_accept_cosmetic_layer_only(self):
        r = compare(self.example(),self.example(13),[(0,0)])
        self.assertEqual((r["protected_cells"],r["changed_cells"],r["changed_tiles_by_layer"]),
                         (2,1,[0,1,0]))
        self.assertFalse(r["gameplay_tested"])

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
    parser.add_argument("--protect", nargs=2, type=int, action="append", default=[])
    parser.add_argument("before", type=Path, nargs="?")
    parser.add_argument("after", type=Path, nargs="?")
    a = parser.parse_args()
    if a.self_test and a.before is None and a.after is None:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Contract)
        outcome = unittest.TextTestRunner(verbosity=2).run(suite)
        if not outcome.wasSuccessful() or outcome.testsRun != 5:
            raise SystemExit(1)
        print("JOHTO_VISUAL_ONLY_CONTRACT_OK cases=5 playable=false files_written=0")
    elif not a.self_test and a.before is not None and a.after is not None:
        print(json.dumps(file_contract(a.before,a.after,a.protect), sort_keys=True))
    else:
        parser.error("provide both map paths, or --self-test")
