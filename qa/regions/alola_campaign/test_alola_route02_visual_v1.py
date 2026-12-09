"""Verify the detached R02 draft and nearby MapID references."""
import json
from pathlib import Path
import unittest


class Route02VisualDraft(unittest.TestCase):
    def test_mapped_approaches_are_separate_and_no_port_is_live(self):
        d = json.loads(Path(__file__).with_name("alola_route02_visual_v1.json").read_text(encoding="utf-8"))
        self.assertEqual((d["map_id"], d["size"], d["tileset"]), (6011, [35, 25], "Kanto FRLG Outside"))
        self.assertTrue(d["reference_only"])
        self.assertFalse(d["live_transfers"])
        self.assertNotIn("events", d)
        self.assertEqual(d["separate_neighbor_map_ids"], {
            "hauoli": 6001, "route_03": 6012, "verdant": 6032,
            "cemeterio": 6033, "campos": 6034, "praia": 6035})
        self.assertGreater(d["candidate_walkable_connected"], 400)
        layers = d["layer_rows"]
        self.assertEqual(len(layers), 3)
        self.assertTrue(all(len(plane) == 25 and all(len(row) == 35 for row in plane) for plane in layers))
        self.assertTrue(all(type(tile) is int and (tile in (0, 48) or 384 <= tile < 4400)
                            for plane in layers for row in plane for tile in row))
        self.assertEqual(layers[0][5][0], 48)
        self.assertEqual(layers[1][7][33], 1182)  # Sealed cave graphic, not a portal.
        self.assertTrue(all(layers[0][y][x] != 48 for x, y in d["proposed_visual_anchors"].values()))
        self.assertLess(d["proposed_visual_anchors"]["rota_3_norte"][1],
                        d["proposed_visual_anchors"]["hauoli_sul"][1])
