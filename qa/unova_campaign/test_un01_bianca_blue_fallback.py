import unittest
from un01_bianca_blue_fallback import draft, inspect
from un02_bianca_house_draft import ARRIVAL
from generate_sinnoh_original_j10a import WALL, at

class BiancaPaletteFallback(unittest.TestCase):
    def test_preserves_usable_story_space(self):
        result=inspect()
        self.assertEqual(result["third_party_tiles_copied"],0)
        self.assertTrue(result["candidate_map_4078_unchanged"])
        self.assertFalse(result["can_install"])

    def test_cannot_block_existing_arrival(self):
        room=draft()
        at(room,1,*ARRIVAL,WALL)
        with self.assertRaises(ValueError):
            inspect(room)
