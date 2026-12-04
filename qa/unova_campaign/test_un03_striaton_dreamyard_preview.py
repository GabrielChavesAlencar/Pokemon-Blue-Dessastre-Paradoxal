import unittest

from un03_striaton_dreamyard_preview import (CITY_S,CITY_S_IN,D,ROCK,S,at,preview,
                                            prove_links,require_port,striaton)

class StriatonDreamyardPreviewTest(unittest.TestCase):
    def test_no_runtime_mount_or_gym_interior(self):
        r,_=preview()
        self.assertFalse(r["can_open_UN03"])
        self.assertFalse(r["gym_interior_drawn"])
        self.assertEqual(r["events_mounted"],0)
        self.assertEqual(r["reference_only_registry"]["UNOVA_STRIATON_GYM"],4067)

    def test_reject_accidental_open_boundary(self):
        _,scenes=preview()
        at(scenes[D],1,12,0,0)
        with self.assertRaisesRegex(ValueError,"unexpected open boundary"):
            prove_links(scenes)

    def test_reject_blocked_landing(self):
        city=striaton()
        at(city,1,*CITY_S_IN,ROCK)
        with self.assertRaisesRegex(ValueError,"adjacent"):
            require_port(city,CITY_S,CITY_S_IN)

    def test_reject_return_on_threshold(self):
        with self.assertRaisesRegex(ValueError,"outside all markers"):
            require_port(striaton(),CITY_S,CITY_S)

    def test_reject_hidden_interior(self):
        _,scenes=preview()
        scenes["GYM"]={}
        with self.assertRaisesRegex(ValueError,"three exterior"):
            prove_links(scenes)
