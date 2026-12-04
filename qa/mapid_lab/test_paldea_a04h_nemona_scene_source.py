"""Prevent accidental activation of the static second battle reference."""
from copy import deepcopy
import unittest

import paldea_a04h_nemona_scene_source as qa


class NemonaSource(unittest.TestCase):
    def setUp(self):
        self.spec,self.gate=qa.local_inputs()

    def test_all_three_stored_starter_variants_with_no_player_tera(self):
        b=qa.inspect(self.spec,self.gate)
        self.assertFalse(b["player_tera"])
        expected={"SPRIGATITO":"QUAXLY","FUECOCO":"SPRIGATITO","QUAXLY":"FUECOCO"}
        for first,species in expected.items():
            with self.subTest(first=first):
                r=qa.preview_result(self.spec,self.gate,first,"in_battle")
                self.assertEqual([(p["species"],p["level"]) for p in r["party"]],[(species,8),("PAWMI",9)])
                self.assertIsNone(r["party"][0]["tera"])
                self.assertEqual(r["party"][1]["tera"],"ELECTRIC")
                self.assertEqual(r["party"][1]["tera_at"],"first_opportunity_if_sent")
        with self.assertRaisesRegex(ValueError,"stored starter"):
            qa.preview_result(self.spec,self.gate,"EEVEE","win")

    def test_both_outcomes_continue_without_blackout_but_gate_never_opens(self):
        for observation in ("win","loss","not_started","in_battle","interrupted","unknown","revisit"):
            r=qa.preview_result(self.spec,self.gate,"FUECOCO",observation)
            self.assertEqual(r["source_story_can_continue"],observation in ("win","loss"))
            self.assertEqual(r["source_blackout"],False if observation in ("win","loss") else None)
            self.assertEqual(r["source_win_rewards"],{"money":540,"revives_after_scene":3} if observation=="win" else None)
            self.assertTrue(all(r[k] is False for k in qa.INERT))

    def test_mock_actor_custom_tera_or_fictional_loss_data_rejected(self):
        for actor_or_battle,attr,value in (
            ("actor","overworld_sprite","npc_placeholder"),("actor","placed",True),
            ("battle","player_tera",True),("battle","reward_loss",{"money":540}),
            ("progression","loss","blackout_or_force_victory")):
            bad=deepcopy(self.spec)
            bad[actor_or_battle][attr]=value
            with self.subTest(attr=attr), self.assertRaises(ValueError):
                qa.inspect(bad,self.gate)

    def test_refuses_gate_receipt_and_fake_physical_triggers(self):
        s=deepcopy(self.gate)
        s["gate"]["quest_gate_receipt"]="synthetic-win"
        with self.assertRaisesRegex(ValueError,"freeze exact gate"):
            qa.inspect(self.spec,s)
        s=deepcopy(self.spec)
        s["position"]["encounter_tile"]=[28,1]
        with self.assertRaisesRegex(ValueError,"fabricated battle trigger"):
            qa.inspect(s,self.gate)


if __name__=="__main__":
    unittest.main()
