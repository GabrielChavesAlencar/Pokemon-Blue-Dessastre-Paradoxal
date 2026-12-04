import unittest
from un02_bianca_access import facade, check_approach, TRAVEL
from source_inventory import opening
from generate_sinnoh_original_j10a import at

class BiancaHouseAccess(unittest.TestCase):
    def test_preserves_pilot_map_and_reaches_house_from_three_doors(self):
        result=facade()
        self.assertEqual(len(result["walk_to_threshold_steps"]),3)
        self.assertTrue(all(n>1 for n in result["walk_to_threshold_steps"].values()))
        self.assertNotEqual(result["nuvema_baseline_sha256"], result["facade_copy_sha256"])
        self.assertFalse(result["native_events"])
        self.assertFalse(result["mapid_allocated"])

    def test_rejects_protected_travel_point(self):
        _,receipt=opening.generate()
        doors=receipt["maps"][opening.NUVEMA]["candidate_doors"]
        with self.assertRaisesRegex(ValueError,"overlaps"):
            check_approach(opening.nuvema(),doors,return_tile=(10,14),threshold=(10,13))

    def test_fails_if_return_tile_is_blocked(self):
        _,receipt=opening.generate()
        doors=receipt["maps"][opening.NUVEMA]["candidate_doors"]
        scene=opening.nuvema()
        at(scene,1,4,17,opening.WALL)
        with self.assertRaisesRegex(ValueError,"blocked facade or return"):
            check_approach(scene,doors)
