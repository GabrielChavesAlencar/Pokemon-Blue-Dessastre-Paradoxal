"""Source-only Los Platos service decision tests."""
from copy import deepcopy
import unittest

import paldea_a04j_los_platos_service_source as qa


class ServiceSource(unittest.TestCase):
    def setUp(self):
        self.d,self.gate=qa.local_inputs()

    def probe(self,kind,at,pressed=True,**args):
        r=qa.preview(self.d,self.gate,kind,at,pressed,**args)
        for key in ("heal_applied","payment_applied","item_added","tutorial_awarded",
                    "respawn_changed","gate_changed","save_written"):
            self.assertFalse(r[key])
        return r

    def test_heal_at_middle_requires_action_and_costs_nothing(self):
        r=self.probe("heal",[27,11,8],party_size=6)
        self.assertTrue(r["source_allows"])
        self.assertEqual(r["quote"]["cost"],0)
        self.assertFalse(self.probe("heal",[27,11,8],False,party_size=6)["source_allows"])
        self.assertFalse(self.probe("heal",[27,11,2],True,party_size=6)["source_allows"])

    def test_shop_prefers_one_explicit_currency_and_local_badge_limits(self):
        # Two Potions can be quoted as 400, from either one currency,
        # never from a mixed balance. At zero badges Super Potion is hidden.
        d=dict(item="POTION",local_badges=0,currency="money",amount=2,balance=400)
        self.assertEqual(self.probe("shop",[29,11,8],**d)["quote"],{"currency":"money","cost":400})
        self.assertTrue(self.probe("shop",[29,11,8],**dict(d,currency="LP"))["source_allows"])
        self.assertFalse(self.probe("shop",[29,11,8],**dict(d,currency="mixed"))["source_allows"])
        self.assertFalse(self.probe("shop",[29,11,8],**dict(d,balance=399))["source_allows"])
        upgraded=dict(d,item="SUPER_POTION",amount=1,balance=700)
        self.assertIsNone(self.probe("shop",[29,11,8],**upgraded)["quote"])
        self.assertTrue(self.probe("shop",[29,11,8],**dict(upgraded,local_badges=1))["source_allows"])
        self.assertFalse(self.probe("shop",[25,11,8],**d)["source_allows"])

    def test_crafting_requires_recipe_points_and_material_together(self):
        d=dict(recipe="019",known=True,lp=200,materials={"RALTS_DUST":3})
        self.assertTrue(self.probe("craft",[25,11,8],**d)["source_allows"])
        self.assertFalse(self.probe("craft",[25,11,8],**dict(d,known=False))["source_allows"])
        self.assertFalse(self.probe("craft",[25,11,8],**dict(d,lp=199))["source_allows"])
        self.assertFalse(self.probe("craft",[25,11,8],**dict(d,materials={"RALTS_DUST":2}))["source_allows"])
        self.assertEqual(self.probe("craft",[25,11,8],**d)["quote"]["material"],"RALTS_DUST")

    def test_original_intro_is_separate_no_actual_reward_or_pose_override(self):
        self.assertEqual(self.d["tutorial_source"]["confirmed_original_points"],5000)
        self.assertIsNone(self.d["tutorial_source"]["current_claim_receipt"])
        fake=deepcopy(self.d)
        fake["active_callbacks"]=1
        with self.assertRaisesRegex(ValueError,"active callback"):
            qa.validation(fake,self.gate)
        fake=deepcopy(self.gate)
        fake["service"][1]["player_pose"]=[40,8,8]
        with self.assertRaisesRegex(ValueError,"wrong map service pose"):
            qa.validation(self.d,fake)


if __name__=="__main__":
    unittest.main()
