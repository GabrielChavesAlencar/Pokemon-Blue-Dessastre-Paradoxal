"""Keep the second Route 1 draft separate from the installed campaign."""
import json
from pathlib import Path
import unittest


class Route01VisualRevision2(unittest.TestCase):
    def test_proposed_shape_and_no_transfers(self):
        folder = Path(__file__).resolve().parent
        doc = json.loads((folder / "alola_route01_visual_v2.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["map_id"], 6010)
        self.assertEqual(doc["size"], [36, 20])
        self.assertEqual(doc["tileset"], "Kanto FRLG Outside")
        self.assertTrue(doc["reference_only"])
        self.assertFalse(doc["live_transfers"])
        self.assertNotIn("events", doc)
        self.assertGreater(doc["candidate_walkable_connected"], 300)
        layers = doc["layer_rows"]
        self.assertEqual(len(layers), 3)
        self.assertTrue(all(len(plane) == 20 and all(len(row) == 36 for row in plane) for plane in layers))
        self.assertTrue(all(type(tile) is int and (tile in (0, 48) or 384 <= tile < 4400)
                            for plane in layers for row in plane for tile in row))
        self.assertEqual(layers[0][1][34], 48)  # Northeast bay.
        self.assertEqual(layers[0][7][19] in (385, 386, 387, 388, 389), True)  # Central green verge.
        self.assertNotEqual(layers[0][15][29], 48)  # Near the proposed house.
        anchors = doc["proposed_visual_anchors"]
        self.assertEqual(set(anchors), {"iki_approach", "first_hau_stand", "starter_stand",
                                       "overlook", "house_approach", "south_approach"})
        for x, y in anchors.values():
            self.assertTrue(0 < x < 35 and 0 < y < 19)
            self.assertNotEqual(layers[0][y][x], 48)
