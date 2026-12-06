"""Strict static proof only: the rollout graph never activates a port."""
from copy import deepcopy
import unittest

import galar_b01c_corridor as c


class Corridor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = c.read_doc("galar_b01c_corridor_plan.json")
        cls.sources = c.layouts()

    def test_materialization_in_memory_stays_inert(self):
        result = c.verify(self.doc,self.sources)
        self.assertEqual(tuple(result["synthetic_fixtures"]),c.IDS)
        self.assertEqual(result["active_edge_pairs"],0)
        self.assertEqual(result["proposed_edge_pairs"],3)
        self.assertEqual(result["separate_caps_unchanged"],3)
        self.assertFalse(result["windows_native"] or result["game_files_written"] or result["integration"])
        self.assertEqual(len({f["sha256_fixture"] for f in result["synthetic_fixtures"].values()}),4)
        self.assertEqual(len(result["land_approach_steps_out_and_back"]),4)

    def test_active_seam_cannot_slip_past_gate(self):
        doc = deepcopy(self.doc)
        doc["edges"][0]["enabled"] = True
        with self.assertRaisesRegex(ValueError,"active transfer"):
            c.verify(doc,self.sources)

    def test_wrong_offset_revoked(self):
        doc = deepcopy(self.doc)
        doc["edges"][1]["dx_if_mounted"] = 0
        with self.assertRaisesRegex(ValueError,"alignment delta"):
            c.verify(doc,self.sources)

    def test_distinct_caps_cannot_get_conflated(self):
        doc = deepcopy(self.doc)
        doc["edges"][2]["points"][1]["cap"] = [14,3]
        with self.assertRaisesRegex(ValueError,"disagrees with authored cap"):
            c.verify(doc,self.sources)
        doc = deepcopy(self.doc)
        doc["rail_service"] = True
        with self.assertRaisesRegex(ValueError,"active gate, a new map, or a train"):
            c.verify(doc,self.sources)

    def test_removing_station_fails(self):
        sources = dict(self.sources)
        del sources[7023]
        with self.assertRaisesRegex(ValueError,"missing or extra"):
            c.verify(self.doc,sources)


if __name__ == "__main__":
    unittest.main()
