"""Fixture-only texture/table tests; no authorized production art or gameplay."""
from copy import deepcopy
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "regions")]
from build_johto_elm_lab_v1 import decode_png, encode_png, table_values
from kalos_opening_terrain import Terrain
from kalos_final_routes import ASCENT, BODY, CREST, layouts, waterfall_layout
from qa.kalos_r22 import detached_palette_clone as clone
from server.ruby_marshal import RubyData, RubyObject


def artifact(width, height, color):
    return encode_png(width, [color * width for _ in range(height)])


def table_words(values):
    n = len(values)
    return RubyData("Table", struct.pack("<5I", 1, n, 1, 1, n) + struct.pack(f"<{n}H", *values))


class DetachedCloneTests(unittest.TestCase):
    def setUp(self):
        # Tiny deterministic stand-ins only. Never use as the game Role5.
        self.donor = artifact(256, 32, bytes((0, 50, 90, 255)))
        slots = 392
        values = {field: [0] * slots for field in clone.FIELDS}
        values["@terrain_tags"][385] = 6
        values["@passages"][385] = 15
        original = {field: table_words(words) for field, words in values.items()}
        self.base = RubyObject("RPG::Tileset", {
            "@id": 1, "@name": b"Outside", "@tileset_name": b"Outside",
            "@autotile_names": [b.encode() for b in clone.ORIGINAL_GROUPS], **original,
        })
        self.pins = {"png": clone.hash_(self.donor), **{k: clone.hash_(v.data) for k, v in original.items()}}
        self.addCleanup(patch.stopall)
        patch.object(clone, "PINS", self.pins).start()
        self.art = {
            "body": artifact(32, 32, bytes((10, 10, 40, 255))),
            "crest": artifact(32, 32, bytes((20, 50, 80, 255))),
        }
        self.witness = {
            "schema": 1, "scope": "DETACHED_KALOS_R22_STATIC_ATLAS_QA",
            "decision": "OWNER_AUTHORED_REVIEWED",
            "review_reference": "fixture:only",
            "art_sha256": {kind: clone.hash_(binary) for kind, binary in self.art.items()},
        }

    def result(self):
        return clone.build_detached_palette(self.base, self.donor, chips=self.art,
                                            verified_art_witness=self.witness)

    def test_old_art_and_all_original_slots_stay_byte_exact(self):
        before = deepcopy(self.base)
        result = self.result()
        self.assertEqual(self.base, before)
        a = result.tileset.attrs
        self.assertEqual(a["@autotile_names"], before.attrs["@autotile_names"])
        self.assertIsNone(a["@id"])
        self.assertEqual(a["@tileset_name"], b"BLUE_KALOS_R22_OUTSIDE_QA")
        self.assertEqual(result.metadata["body_tile"], 392)
        self.assertEqual(result.metadata["crest_tile"], 393)
        self.assertEqual(result.metadata["map_ids_allocated"], [])
        for key in ("installed", "map_linked", "native_gameplay_verified"):
            self.assertIs(result.metadata[key], False)
        old_rows = decode_png(self.donor)[2]
        new_width, new_height, new_rows = decode_png(result.png)
        self.assertEqual((new_width, new_height, new_rows[:32]), (256, 64, old_rows))
        self.assertEqual(new_rows[32][:128], decode_png(self.art["body"])[2][0])
        self.assertEqual(new_rows[32][128:256], decode_png(self.art["crest"])[2][0])
        self.assertEqual(new_rows[32][256:], bytes(6 * 128))
        for key, suffix in (("@terrain_tags", [8, 9, 0, 0, 0, 0, 0, 0]),
                            ("@passages", [15] * 8), ("@priorities", [0] * 8)):
            old = table_values(before.attrs[key].data, 1)[1]
            shape, words = table_values(a[key].data, 1)
            self.assertEqual(shape, (400, 1, 1))
            self.assertEqual(list(words), list(old) + suffix)

    def test_missing_invalid_or_unbound_rights_stays_blocked(self):
        with self.assertRaisesRegex(ValueError, "art witness"):
            clone.build_detached_palette(self.base, self.donor, chips=self.art)
        self.witness["decision"] = "ROM_ART_PUBLICLY_REACHABLE"
        with self.assertRaisesRegex(ValueError, "license"):
            self.result()
        self.witness["decision"] = "OWNER_PERMISSION_VERIFIED"
        self.art["crest"] = self.art["body"]
        with self.assertRaisesRegex(ValueError, "not bound"):
            self.result()
        self.witness["art_sha256"]["crest"] = clone.hash_(self.art["crest"])
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.result()

    def test_nonmatching_role5_or_nonempty_unverified_art_stays_blocked(self):
        self.base.attrs["@autotile_names"][5] = b"Foreign Water"
        with self.assertRaisesRegex(ValueError, "autotile groups"):
            self.result()
        self.base.attrs["@autotile_names"][5] = b"Water rock"
        self.base.attrs["@passages"] = table_words([0] * 392)
        with self.assertRaisesRegex(ValueError, "table has changed"):
            self.result()
        self.donor = artifact(256, 32, bytes((0, 50, 89, 255)))
        with self.assertRaisesRegex(ValueError, "not a substitute"):
            self.result()

    def test_transparent_and_wrong_size_art_fail_even_with_matching_digest(self):
        for asset in (artifact(32, 32, bytes(4)), artifact(32, 16, bytes((0, 50, 90, 255)))):
            self.art["body"] = asset
            self.witness["art_sha256"]["body"] = clone.hash_(asset)
            with self.assertRaisesRegex(ValueError, "visible 32x32"):
                self.result()

    def test_actual_generator_recognizes_only_new_detached_typed_slots(self):
        candidate = self.result()
        # Local one-element test palette list only; candidate receives no ID.
        sheets = [None, candidate.tileset]
        a = candidate.tileset.attrs
        context = (1, a["@passages"].data, 400, {385}, clone.hash_(candidate.png), a["@terrain_tags"])
        no_io = lambda *_: self.fail("must not resolve outside assets on these regular slots")
        source = layouts({"SNOWBELLE": Terrain(37, 25).layout()})["R22"]
        spec, _, proof = waterfall_layout(source, context, sheets, None, no_io)
        self.assertEqual(proof["body_tile"], 392)
        self.assertEqual(proof["crest_tile"], 393)
        self.assertEqual(proof["pool"]["tile"], 385)
        for x, y in BODY | {ASCENT}:
            self.assertEqual(spec["local_tile_slots"][y][x], (392, 0))
        x, y = CREST
        self.assertEqual(spec["local_tile_slots"][y][x], (393, 0))
        self.assertIsNone(candidate.tileset.attrs["@id"])
        self.assertFalse(candidate.metadata["native_gameplay_verified"])


if __name__ == "__main__":
    unittest.main()
