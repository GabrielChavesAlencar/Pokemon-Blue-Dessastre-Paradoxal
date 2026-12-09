"""The third visual draft validates contour joins without installing a map."""
import json
from pathlib import Path
import unittest


class Route01VisualContours(unittest.TestCase):
    def test_connected_terraces_and_real_shoreline_tiles(self):
        d = json.loads(Path(__file__).with_name("alola_route01_visual_v3.json").read_text(encoding="utf-8"))
        self.assertEqual((d["map_id"], d["size"], d["tileset"]), (6010, [36, 20], "Kanto FRLG Outside"))
        self.assertEqual(d["kind"], "reference_fidelity_visual_draft_v3")
        self.assertTrue(d["reference_only"])
        self.assertFalse(d["live_transfers"])
        self.assertGreater(d["candidate_walkable_connected"], 300)
        layers = d["layer_rows"]
        self.assertEqual(len(layers), 3)
        self.assertTrue(all(len(z) == 20 and all(len(row) == 36 for row in z) for z in layers))
        allowed = {1119, 1127, 1128, 1129, 1130, 1139, 1143, 1147, 1151,
                   1185, 1194, 1195, 1197, 1198, 1203, 1205, 1210, 1211, 1212, 1213}
        for name, cells in d["contours"].items():
            contour = {tuple(c) for c in cells}
            self.assertGreater(len(contour), 10)
            self.assertTrue(all(layers[1][y][x] in allowed for x, y in contour))
            if name == "coast_rim":
                self.assertGreaterEqual(len(contour), 30)
                continue
            connected = {next(iter(contour))}
            todo = list(connected)
            while todo:
                x, y = todo.pop()
                for a, b in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                    if (a, b) in contour and (a, b) not in connected:
                        connected.add((a, b))
                        todo.append((a, b))
            self.assertEqual(connected, contour, f"{name}: disconnected cliff pieces")
        self.assertEqual(set(d["contours"]), {"west_bluff", "southern_terrace", "lower_terrace", "coast_rim"})
