import unittest
from un03_striaton_gym_door_proposal import CITY_DOOR, CITY_LANDING, GYM_DOOR, inspect
from un03_striaton_gym_floorplan import ENTRY

class GymDoorSpecimenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=inspect()

    def test_reciprocal_distinct_landings(self):
        out,ret=self.proof["directions"]
        self.assertEqual((out["threshold"],out["landing"]),(CITY_DOOR,ENTRY))
        self.assertEqual((ret["threshold"],ret["landing"]),(GYM_DOOR,CITY_LANDING))
        self.assertNotEqual(out["threshold"],ret["landing"])
        self.assertNotEqual(ret["threshold"],out["landing"])

    def test_foyer_and_existing_routes_remain_independent(self):
        self.assertTrue(self.proof["leader_still_blocked"])
        self.assertTrue(all(n>0 for n in self.proof["city_walk_lengths"].values()))

    def test_no_installed_data(self):
        for name in ("maps_mounted","map_ids_allocated","event_count"):
            self.assertEqual(self.proof[name],0)
        self.assertFalse(self.proof["native_tested"])

if __name__=="__main__":
    unittest.main()
