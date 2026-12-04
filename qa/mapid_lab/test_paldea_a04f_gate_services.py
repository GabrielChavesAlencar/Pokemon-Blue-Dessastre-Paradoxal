"""A04f test contracts; no runtime side effects."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_a04f_gate_services as qa


class GateAndLosPlatosServices(unittest.TestCase):
    def setUp(self):
        self.spec,self.town,self.area,self.city,self.reg,self.catalog=qa.local_inputs()

    def test_pair_remains_locked_and_faces_away_from_the_reverse_touch(self):
        rows=qa.validate(self.spec,self.town,self.area,self.city)
        self.assertEqual([r["player_pose"] for r in rows],[[25,11,8],[27,11,8],[29,11,8],None])
        g=self.spec["gate"]
        self.assertEqual((g["exterior"]["id"],g["interior"]["id"]),(8012,8002))
        self.assertEqual((g["exterior"]["return_facing"],g["interior"]["return_facing"]),(2,8))
        self.assertEqual(g["commissioned_doors"],0)
        self.assertIsNone(g["quest_gate_receipt"])

    def test_wrong_region_reciprocal_rotations_and_premature_scene_fail(self):
        for bad in ("region","facing","premature"):
            s=deepcopy(self.spec)
            if bad=="region":
                s["gate"]["interior"]["id"]=8001
            elif bad=="facing":
                s["gate"]["interior"]["return_facing"]=2
            else:
                s["gate"]["quest_gate_receipt"]="fabricated-win"
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                qa.validate(s,self.town,self.area,self.city)

    def test_area_center_is_pose_deferred_and_never_replaces_los_platos(self):
        for bad in ("move_heal","unknown_sprite","fast_travel","respawn"):
            s=deepcopy(self.spec)
            if bad=="move_heal":
                s["service"][1]["id"]=8012
            elif bad=="unknown_sprite":
                s["service"][3]["player_pose"]=[40,8,8]
            elif bad=="fast_travel":
                s["policy"]["healing"]="unlocks the south gate"
            else:
                s["policy"]["respawn"]="warp to 8002"
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                qa.validate(s,self.town,self.area,self.city)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_real_source_masks_keep_gate_closed_and_prove_service_approaches(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"])
        r=qa.audit(lambda n:qa.cabo.read(root,n),"source",self.spec,self.town,self.area,self.city,
                   self.reg,self.catalog)
        self.assertEqual(r["protected_index_entries"],221)
        self.assertEqual(r["files_written"],0)
        self.assertEqual(r["active_warps"],0)
        self.assertEqual(r["active_services"],0)
        self.assertFalse(r["respawn_activated"])
        self.assertFalse(r["native_gate_or_service_tested"])


if __name__=="__main__":
    unittest.main()
