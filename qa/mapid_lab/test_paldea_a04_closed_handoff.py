"""Detached Paldea A04 graph-role tests, no travel events."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_a04_closed_handoff as plan


class Handoff(unittest.TestCase):
    def setUp(self):
        self.spec,self.town,self.area,self.reg,self.catalog=plan.local_inputs()

    def test_three_reciprocal_roles_are_unique_and_closed(self):
        r=plan.inspect_roles(self.spec,self.town,self.area)
        self.assertEqual([row["role"] for row in r],["southern_town_entry","west_road","north_road"])
        self.assertEqual([row["area_one"]["zone"] for row in r],["lower","upper","upper"])
        self.assertEqual({row["state"] for row in r},{"closed"})
        self.assertEqual({row["area_one"]["id"] for row in r},{8012})
        self.assertEqual({row["los_platos"]["id"] for row in r},{8001})

    def test_wrong_source_pin_or_explicit_activation_rejected(self):
        bad=deepcopy(self.spec)
        bad["confirmed_origins"]["area_one"]["id"]=8002
        with self.assertRaisesRegex(ValueError,"unreviewed map pins"):
            plan.inspect_roles(bad,self.town,self.area)
        bad=deepcopy(self.spec)
        bad["pairs"][1]["state"]="enabled"
        with self.assertRaisesRegex(ValueError,"activated handoff pair"):
            plan.inspect_roles(bad,self.town,self.area)

    def test_mislabeled_upper_pair_or_north_shortcut_rejected(self):
        bad=deepcopy(self.town)
        bad["edges"][1]["target"]="paldea:sv:mesagoza"
        with self.assertRaisesRegex(ValueError,"nonreciprocal destination"):
            plan.inspect_roles(self.spec,bad,self.area)
        bad=deepcopy(self.area)
        bad["zones"]["upper"].remove("los_platos_from_west")
        with self.assertRaisesRegex(ValueError,"authored approach"):
            plan.inspect_roles(self.spec,self.town,bad)

    def test_do_not_alias_west_and_north_approaches(self):
        bad=deepcopy(self.town)
        bad["edges"][2]["approach"]=bad["edges"][1]["approach"]
        bad["edges"][2]["cap"]=bad["edges"][1]["cap"]
        with self.assertRaisesRegex(ValueError,"distinct routes share"):
            plan.inspect_roles(self.spec,bad,self.area)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_actual_passage_masks_still_close_all_endpoints(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve()
        r=plan.verify(lambda name:plan.cabo.read(root,name),"source",self.spec,
                      self.town,self.area,self.reg,self.catalog)
        self.assertEqual(r["previous_index_entries_preserved"],221)
        self.assertEqual(r["transfers_activated"],0)
        self.assertFalse(r["native_walk_or_return_verified"])


if __name__=="__main__":
    unittest.main()
