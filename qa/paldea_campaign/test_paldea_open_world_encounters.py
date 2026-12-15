import unittest
from hashlib import sha256

from paldea_open_world_encounters import bake_land_layer, render_land_pbs


class Wilderness(unittest.TestCase):
    def setUp(self):
        raw = b"fixture"
        tags = [0] * 387
        tags[386] = 31  # Fixture ID, not a reserved production terrain tag.
        self.args = dict(map_id=8015, map_bytes=raw, expected_sha256=sha256(raw).hexdigest(),
                         width=3, height=2, cells=[385, 385, 385, 384, 385, 385] + [0]*12,
                         mask=[".W.", "..W"], events=[(0, 0)], reserved=[(1, 1), (2, 0)],
                         dry_floor=385, wilderness=386, passages=[0]*387, priorities=[0]*387,
                         terrain_tags=tags, land_tag=31)

    def test_tags_open_floor_only(self):
        out, points = bake_land_layer(**self.args)
        self.assertEqual(points, [(1, 0), (2, 1)])
        self.assertEqual(out, [385, 386, 385, 384, 385, 386] + [0]*12)
        self.assertNotIn(386, self.args["cells"])

    def test_masks_reject_safe_occupied_warps_and_blocked(self):
        for mask in (["W..", "..."], ["..W", "..."], ["...", ".W."], ["...", "W.."]):
            with self.subTest(mask=mask), self.assertRaises(ValueError):
                bake_land_layer(**(self.args | {"mask": mask}))

    def test_refuses_drift_or_other_regions(self):
        for override in ({"map_id": 7011}, {"map_bytes": b"changed"}, {"land_tag": 0},
                         {"priorities": [0]*386 + [1]},
                         {"cells": self.args["cells"][:7] + [42] + [0]*10}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                bake_land_layer(**(self.args | override))

    def test_map_specific_native_tables(self):
        self.assertEqual(render_land_pbs(8015, 12, {"Land":[(100,"LECHONK",5,7)],
                         "LandNight":[(100,"HOUNDOUR",6,8)]}, {"LECHONK","HOUNDOUR"}),
                         "[8015]\nLand,12\n    100,LECHONK,5,7\nLandNight,12\n    100,HOUNDOUR,6,8\n")

    def test_invalid_pbs_refused(self):
        for tables in ({"Water":[(100,"LECHONK",5,7)]}, {"Land":[(100,"UNKNOWN",2,5)]},
                       {"Land":[(100,"LECHONK",8,7)]}, {"Land":[]}):
            with self.subTest(tables=tables), self.assertRaises(ValueError):
                render_land_pbs(8015, 12, tables, {"LECHONK"})


if __name__ == "__main__":
    unittest.main()
