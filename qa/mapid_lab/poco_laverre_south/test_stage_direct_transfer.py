#!/usr/bin/env python3
"""Tiny synthetic RPG Marshal fixture. No project binaries or save fixtures."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

from audit_native import PAIRS, audit
from stage_direct_transfer import DIMS, REVIEW_SCOPE, stage
from server.ruby_marshal import integer

FILES = ("MapInfos.rxdata", "Tilesets.rxdata", "Map5074.rxdata",
         "Map5076.rxdata", "Map5123.rxdata")


def st(s):
    return integer(len(s)) + s


def sym(s):
    return b":" + st(s.encode())


def obj(name, attrs):
    return b"o" + sym(name) + integer(len(attrs)) + b"".join(
        sym("@" + key) + value for key, value in attrs.items())


def num(n):
    return b"i" + integer(n)


def array(rows):
    return b"[" + integer(len(rows)) + b"".join(rows)


def hash_map(rows):
    return b"{" + integer(len(rows)) + b"".join(num(key) + value for key, value in rows.items())


def table(w, h, d, fill):
    raw = struct.pack("<5I", 3, w, h, d, w*h*d) + struct.pack("<H", fill) * (w*h*d)
    return b"u" + sym("Table") + st(raw)


def command(code, params):
    return obj("RPG::EventCommand", {"code":num(code), "indent":num(0), "parameters":array(list(map(num, params)))})


def event(n, pt, params):
    condition = obj("RPG::Event::Page::Condition", dict.fromkeys(
        ("switch1_valid", "switch2_valid", "self_switch_valid", "variable_valid"), b"F"))
    page = obj("RPG::Event::Page", {
        "condition":condition, "through":b"T", "trigger":num(1),
        "list":array([command(201, params), command(0, [])]),
    })
    return obj("RPG::Event", {"id":num(n), "x":num(pt[0]), "y":num(pt[1]), "pages":array([page])})


def fixture(path, missing=False):
    wrong = [0, 1, 6, 7, 2, 0]
    map_events = {}
    for i,(source, pt, _, target, arrive) in enumerate(PAIRS, start=1):
        if missing and i == 3:
            continue
        params = wrong if i == 3 else [0, target, *arrive, 2, 0]
        map_events.setdefault(source, {})[i] = event(i, pt, params)
    entries = {
        "MapInfos.rxdata":hash_map({n: obj("RPG::MapInfo", {"name":b'"'+st(b"Fixture")}) for n in DIMS}),
        "Tilesets.rxdata":array([b"0", obj("RPG::Tileset", {
            "passages":table(400, 1, 1, 0),
            "terrain_tags":table(400, 1, 1, 0),
        })]),
    }
    for n,(w,h) in DIMS.items():
        entries[f"Map{n}.rxdata"] = obj("RPG::Map", {
            "width":num(w), "height":num(h), "tileset_id":num(1),
            "data":table(w,h,3,386), "events":hash_map(map_events[n]),
        })
    for name, body in entries.items():
        (path/name).write_bytes(b"\x04\x08" + body)
    return {
        "scope":REVIEW_SCOPE, "evidence":"synthetic test only",
        "walk_verified_both_ways":True, "all_four_contacts_checked":True, "tilesets_confirmed":True,
        "sha256":{name:hashlib.sha256((path/name).read_bytes()).hexdigest() for name in FILES},
        "edits":[{"map":5076, "trigger":[12,17], "event":3, "before":wrong}],
    }


class LaverreFixture(unittest.TestCase):
    def test_patch_only_signed_operand_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            review = fixture(folder)
            affected = folder/"Map5076.rxdata"
            old = affected.read_bytes()
            self.assertEqual([True, True, False, True],
                             [r["native_event_matches_signed_source"] for r in audit(folder)["connections"]])
            output = stage(folder, review)
            self.assertEqual(set(output), {"Map5076.rxdata"})
            # Compare the entire payload against a single expected command splice.
            self.assertEqual(old.replace(command(201,[0,1,6,7,2,0]),
                                         command(201,[0,5123,17,1,2,0]),1),
                             output["Map5076.rxdata"])
            self.assertEqual(old, affected.read_bytes())
            affected.write_bytes(output["Map5076.rxdata"])
            self.assertTrue(all(r["native_event_matches_signed_source"] for r in audit(folder)["connections"]))

    def test_missing_event_never_inserted(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            review = fixture(folder, missing=True)
            with self.assertRaisesRegex(ValueError, r"Contato ausente"):
                stage(folder, review)

    def test_hash_drift_and_wrong_ownership_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            review = fixture(folder)
            review["sha256"]["Map5074.rxdata"] = "a"*64
            with self.assertRaisesRegex(ValueError, "Mudaram os bytes"):
                stage(folder, review)
            review = fixture(folder)
            review["edits"][0]["event"] = 99
            with self.assertRaisesRegex(ValueError, "Contato ausente"):
                stage(folder, review)


if __name__ == "__main__":
    unittest.main()
