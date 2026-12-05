import unittest
from un03_striaton_gym_native_geometry import inspect

class GymNativeFormatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=inspect()

    def test_closed_curtains_both_keep_the_leader_inaccessible(self):
        self.assertIsNone(self.proof["entry_to_leader"]["0"])
        self.assertIsNone(self.proof["entry_to_leader"]["1"])

    def test_full_corridor_and_protective_scope(self):
        self.assertGreaterEqual(self.proof["entry_to_leader"]["2"],24)
        self.assertEqual(self.proof["checked_cells"],23*31*3)
        self.assertEqual(self.proof["event_count"],0)
        self.assertEqual(self.proof["map_ids_allocated"],0)
        self.assertEqual(self.proof["maps_mounted"],0)
        self.assertFalse(self.proof["native_tested"])

if __name__=="__main__":
    unittest.main()
