import copy
import json
import unittest
from al00_baseline import LAB, check


class AlolaBaselineTest(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((LAB / "alola_lab_candidate.json").read_text(encoding="utf-8"))
        self.registry = json.loads((LAB / "extended_registry.json").read_text(encoding="utf-8"))

    def test_current_references_do_not_install_anything(self):
        c0, r0 = copy.deepcopy(self.catalog), copy.deepcopy(self.registry)
        result = check(self.catalog, self.registry)
        self.assertEqual((result["references"], result["map_ids_allocated"]), (94, 0))
        self.assertFalse(result["installed"])
        self.assertFalse(result["native"])
        self.assertEqual((self.catalog, self.registry), (c0, r0))

    def test_overlap_from_other_region_rejected(self):
        self.registry["maps"]["test:kanto:foreign"] = {"id": 6010, "owner": "kanto"}
        with self.assertRaisesRegex(ValueError, "collision"):
            check(self.catalog, self.registry)

    def test_foreign_owner_even_without_direct_overlap_rejected(self):
        self.registry["maps"]["test:kanto:foreign"] = {"id": 6094, "owner": "kanto"}
        with self.assertRaisesRegex(ValueError, "foreign owner"):
            check(self.catalog, self.registry)

    def test_promotion_rejected(self):
        self.catalog["maps"][0]["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "promotion"):
            check(self.catalog, self.registry)

    def test_visitor_cannot_be_reclassified_as_new_game(self):
        role = next(row for row in self.catalog["roles"] if row["role"] == "regional_agent_arrival")
        role["scope"] = "story"
        with self.assertRaisesRegex(ValueError, "regional_agent_arrival"):
            check(self.catalog, self.registry)

    def test_unverified_coordinates_rejected(self):
        self.catalog["roles"][0]["position"] = [1, 2]
        with self.assertRaisesRegex(ValueError, "position changed"):
            check(self.catalog, self.registry)
