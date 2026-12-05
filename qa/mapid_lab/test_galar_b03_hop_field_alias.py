from copy import deepcopy
import os
from pathlib import Path
import unittest

from galar_b03_hop_field_alias import probe, read_plan, receipt


class Hop(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ["BLUE_GALAR_QA_HOP_ROOT"])
        self.plan=read_plan()

    def run_alias(self,mid,stage,actor="Hop",slot="field_walk"):
        return probe(self.root,self.plan,actor=actor,map_context=mid,stage=stage,slot=slot)

    def test_only_two_proved_stage_contexts(self):
        self.assertEqual(self.run_alias(7002,"hop_west_victory"),"trainer_YOUNGSTER")
        self.assertEqual(self.run_alias(7003,"hop_turffield_welcome"),"trainer_YOUNGSTER")

    def test_no_hop_identity_leak_to_b01_or_route5_or_other_actor(self):
        for mid,phase in ((7000,"hop_west_victory"),(7011,"hop_turffield_welcome"),
                          (7015,"hop_bridge"),(7002,"hop_turffield_welcome")):
            with self.subTest(mid=mid,phase=phase):
                self.assertIsNone(self.run_alias(mid,phase))
        self.assertIsNone(self.run_alias(7002,"hop_west_victory","Bede"))

    def test_no_battle_or_production_promotion(self):
        self.assertIsNone(self.run_alias(7002,"hop_west_victory",slot="trainer_front"))
        r=receipt(self.root,self.plan)
        self.assertFalse(r["native"] or r["production"] or r["story_unlocked"])
        self.assertTrue(r["placeholder"])
        self.assertEqual(r["game_events_activated"]+r["asset_files_redistributed"]+r["battle_graphics_bound"],0)

    def test_wrong_graphic_or_no_placeholder_is_rejected(self):
        for k,v in (("fallback_only",False),("graphic","trainer_RIVAL"),("actor","Milo"),("production",True)):
            bad=deepcopy(self.plan)
            bad[k]=v
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,"provenance"):
                receipt(self.root,bad)


if __name__=="__main__":
    unittest.main(verbosity=2)
