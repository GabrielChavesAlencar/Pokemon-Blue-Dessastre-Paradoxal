"""Guard the optional visual sector; do not install it or mark it native."""
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


class Route01VisualCandidate(unittest.TestCase):
    def test_detached_planes_and_legacy_anchors(self):
        doc = json.loads((HERE / "alola_route01_visual_candidate.json").read_text(encoding="utf-8"))
        self.assertEqual((doc["map_id"], doc["size"], doc["reference_only"]), (6010, [34, 29], True))
        self.assertEqual(doc["tileset"], "Kanto FRLG Outside")
        self.assertEqual(doc["sealed_caps"], [[7, 0], [33, 24]])
        self.assertEqual(doc["anchors"]["iki_stairs"], [7, 1])
        self.assertEqual(doc["anchors"]["starter_grass"], [11, 18])
        self.assertEqual(doc["anchors"]["hau_battle_approach"], [7, 5])
        self.assertEqual(doc["extra_anchors"]["home_route_arrival"], [31, 24])
        layers = doc["layer_rows"]
        self.assertEqual(len(layers), 3)
        self.assertTrue(all(len(side) == 29 and all(len(row) == 34 for row in side) for side in layers))
        self.assertTrue(all(type(tile) is int and (tile in (0, 48) or 384 <= tile < 4400)
                            for plane in layers for row in plane for tile in row))
        self.assertEqual(layers[0][18][11], 390)
        self.assertTrue(all(layers[0][y][x] not in (0, 48) for x, y in doc["protected_legacy_walk"]))
        self.assertGreaterEqual(len(doc["protected_legacy_walk"]), 65)
        self.assertNotIn("events", doc)
        self.assertNotIn("transfers", doc)
