import copy
from inspect import signature
import json
from pathlib import Path
import sys
import unittest

from qa.kalos_campaign import audit_inventory as p

LEDGER = Path(sys.argv.pop())
RAW = LEDGER.read_bytes()

class Inventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = p.rows_from(RAW)
        cls.layouts = p.opening_layouts(**dict.fromkeys(signature(p.opening_layouts).parameters, True))

    def test_verified_baseline(self):
        result = p.audit(self.rows, self.layouts)
        self.assertEqual(result["maps_listed"], 165)
        self.assertEqual(result["same_geometry_sha"], 165)
        self.assertEqual(result["original_opening"], 11)
        self.assertGreater(result["reciprocal_symbolic_edges"], 0)
        self.assertEqual(sum(result["declared_components"]), 165)

    def test_donor_hash_and_duplicate_ids_block(self):
        with self.assertRaisesRegex(ValueError, "immutable ledger"):
            p.rows_from(RAW+b" ")
        altered = copy.deepcopy(self.rows)
        altered[1]["id"] = altered[0]["id"]
        with self.assertRaisesRegex(ValueError, "overlapping"):
            p.audit(altered, self.layouts)

    def test_changed_tiles_or_missing_reciprocal_gate_block(self):
        tiles = copy.deepcopy(self.layouts)
        name = self.rows[0]["symbol"]
        tiles[name]["local_tile_slots"][0][0] = (1, 0, 0)
        with self.assertRaisesRegex(ValueError, "geometry differs"):
            p.audit(self.rows, tiles)
        portals = copy.deepcopy(self.layouts)
        dest = next(iter(portals[name]["links"]))
        del portals[dest]["links"][name]
        with self.assertRaisesRegex(ValueError, "Unpaired"):
            p.audit(self.rows, portals)

if __name__ == "__main__":
    unittest.main()
