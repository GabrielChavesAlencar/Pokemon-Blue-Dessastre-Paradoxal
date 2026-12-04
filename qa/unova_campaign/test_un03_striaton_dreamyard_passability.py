from copy import deepcopy
import unittest

from un03_striaton_dreamyard_passability import (CITY_S_IN,GRASS,R,S,TREE,decode1,inspect,map_objects,
                                               palette,route_drawing,table1,validate_palette,verify_collisions)
from un03_striaton_dreamyard_preview import preview
from generate_sinnoh_original_j10a import at

class Unova03PaletteTest(unittest.TestCase):
    def setUp(self):
        self.report,self.scenes=preview()
        self.png,_,self.tables=palette()
        self.existing=map_objects({R:route_drawing()},self.png)[R]

    def test_four_directional_proposals_no_mount(self):
        r=inspect()
        self.assertEqual(len(r["reciprocal_proposals"]),4)
        self.assertTrue(r["original_route2_north_closed"])
        self.assertFalse(r["mapinfos_generated"])
        self.assertFalse(r["can_open_UN03"])

    def test_collision_rule_drift_is_rejected(self):
        t=deepcopy(self.tables)
        p=decode1(t[1].attrs["@passages"])
        p[TREE]=0
        t[1].attrs["@passages"]=table1(p)
        with self.assertRaisesRegex(ValueError,"invariants changed"):
            validate_palette(t)

    def test_grass_encounter_tag_altered_is_rejected(self):
        t=deepcopy(self.tables)
        p=decode1(t[1].attrs["@terrain_tags"])
        p[GRASS]=7
        t[1].attrs["@terrain_tags"]=table1(p)
        with self.assertRaisesRegex(ValueError,"invariants changed"):
            validate_palette(t)

    def test_blocked_striaton_arrival_is_rejected(self):
        at(self.scenes[S],1,*CITY_S_IN,TREE)
        w=map_objects(self.scenes,self.png)
        with self.assertRaisesRegex(ValueError,"landing"):
            verify_collisions(w,self.tables,self.existing)

    def test_no_stealth_opening_of_route_2(self):
        w=map_objects(self.scenes,self.png)
        with self.assertRaisesRegex(ValueError,"original Route 2 north"):
            verify_collisions(w,self.tables,w[R])
