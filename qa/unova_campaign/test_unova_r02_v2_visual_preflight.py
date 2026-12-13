import json
import unittest

from unova_r02_v2_visual_preflight import audit, SOURCE

class Route2V2(unittest.TestCase):
    def test_road_only_does_not_prove_roundtrip(self):
        proof = audit(json.loads(SOURCE.read_bytes()))
        self.assertEqual(proof["road_cells"], 208)
        self.assertGreater(proof["north_ignoring_ledges"], 0)
        self.assertGreater(proof["south_with_candidate_one_way_ledges"], 0)
        self.assertIsNone(proof["north_with_candidate_one_way_ledges"])
        self.assertFalse(proof["bound_events"])
        self.assertFalse(proof["north_activated"])
        self.assertEqual(proof["flank_grid_cells_added"], 21)
        self.assertEqual(proof["north_with_candidate_flanks"], 82)
        self.assertEqual(proof["south_with_candidate_flanks"], 72)
        self.assertFalse(proof["candidate_flanks_mounted"])
