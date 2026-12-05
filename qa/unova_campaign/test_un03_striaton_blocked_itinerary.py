import unittest
from un03_striaton_blocked_itinerary import D, G, ITINERARY, R, S, inspect

class StriatonCandidateItineraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=inspect()

    def test_complete_symbolic_loop(self):
        route=tuple((leg["from"],leg["to"]) for leg in self.proof["legs"])
        self.assertEqual(route,ITINERARY)
        self.assertEqual(route,((R,S),(S,G),(G,S),(S,D),(D,S),(S,R)))
        self.assertTrue(all(leg["steps"]>0 for leg in self.proof["legs"]))
        self.assertGreater(self.proof["return_to_route2_south"],0)

    def test_roads_preview_does_not_open_original_geometry(self):
        self.assertTrue(self.proof["original_north_closed"])
        self.assertTrue(self.proof["leader_locked"])
        self.assertFalse(self.proof["native_tested"])
        self.assertEqual(self.proof["map_ids_allocated"],0)
        self.assertEqual(self.proof["maps_mounted"],0)

if __name__=="__main__":
    unittest.main()
