"""Keep the proposed pair inert, scoped and bidirectional."""
from copy import deepcopy
import unittest

import galar_b01c_wedgehurst_station_doors as d


class DoorCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = d.c.read_doc("galar_b01c_wedgehurst_station_doors.json")

    def test_reciprocal_blueprint_without_any_active_events(self):
        result = d.verify(self.plan)
        self.assertEqual(result["marker"],d.MARKER)
        self.assertEqual(result["candidate_directional_records"],2)
        self.assertEqual(result["independent_caps_checked"],9)
        self.assertEqual(tuple(result["sealed_source_fixture_sha256"]),(7001,7023))
        self.assertFalse(any(result[k] for k in ("active_events","active_warps","active_rail_service",
                                                  "compiled_map_files_written","windows_native")))

    def test_wrong_destinations_and_extra_command_rejected(self):
        for mutate in (
            lambda p:p["doors"][0]["commands"][0][1].__setitem__(1,7011),
            lambda p:p["doors"][1]["commands"][0][1].__setitem__(2,4),
            lambda p:p["doors"][1]["commands"].insert(1,[355,["unreviewed_script"]]),
        ):
            plan = deepcopy(self.plan)
            mutate(plan)
            with self.assertRaisesRegex(ValueError,"destination, facing, or allowed command"):
                d.verify(plan)

    def test_wrong_cap_or_trigger_rejected(self):
        changed = deepcopy(self.plan)
        changed["doors"][1]["cap"] = [14,3]
        with self.assertRaisesRegex(ValueError,"wrong authored station cap"):
            d.verify(changed)
        changed = deepcopy(self.plan)
        changed["doors"][0]["mode"] = "player_touch"
        with self.assertRaisesRegex(ValueError,"activation or trigger mode"):
            d.verify(changed)

    def test_product_and_rail_are_not_features_of_this_candidate(self):
        for key in ("product_active","rail_service"):
            plan = deepcopy(self.plan)
            plan[key] = True
            with self.assertRaisesRegex(ValueError,"not an inert station-door candidate"):
                d.verify(plan)
        plan = deepcopy(self.plan)
        plan["doors"][0]["enabled"] = True
        with self.assertRaisesRegex(ValueError,"activation or trigger mode"):
            d.verify(plan)

    def test_reject_if_three_new_maps_were_claimed_without_owner(self):
        registry = d.c.read_doc("extended_registry.json")
        registry["maps"]["other:station"] = {"id":7023}
        with self.assertRaisesRegex(ValueError,"collision for 7023"):
            d.verify(self.plan,registry=registry)


if __name__ == "__main__":
    unittest.main()
