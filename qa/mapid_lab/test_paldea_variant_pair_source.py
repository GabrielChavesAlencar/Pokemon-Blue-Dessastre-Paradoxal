"""Synthetic fixtures for same-save variants; no branch flags or map writes."""
from dataclasses import replace
import unittest

import paldea_variant_pair_source as qa


class VariantPair(unittest.TestCase):
    def setUp(self):
        self.spec=qa.local_inputs()
        self.returned=qa.ProofFixture(legend_choice="KORAIDON",mounted_species="KORAIDON",
            initial_anchor="synthetic:choice-spot",physically_returned_to="synthetic:choice-spot",native_local_league=True)

    def result(self,fixture):
        return qa.evaluate(self.spec,fixture)

    def test_both_choices_same_local_anchor_never_rebind_the_mount(self):
        for primary,other in (("KORAIDON","MIRAIDON"),("MIRAIDON","KORAIDON")):
            r=self.result(replace(self.returned,legend_choice=primary,mounted_species=primary))
            self.assertTrue(r["synthetic_candidate_only"])
            self.assertEqual(r["companion_unchanged"],primary)
            self.assertEqual(r["counterpart"],other)
            self.assertEqual(r["encounters_activated"],0)
            self.assertEqual(r["saves_written"],0)

    def test_bad_return_missing_bond_other_league_or_duplicate_refuse(self):
        for mutate in (dict(physically_returned_to="synthetic:alternate-place"),dict(initial_anchor=None),
            dict(physically_returned_to=None),dict(mounted_species=None),dict(counterpart_previously_caught=True),
            dict(native_local_league=False,other_region_league=True)):
            with self.subTest(mutate=mutate):
                self.assertFalse(self.result(replace(self.returned,**mutate))["synthetic_candidate_only"])
        with self.assertRaisesRegex(ValueError,"mount cannot be rebound"):
            self.result(replace(self.returned,mounted_species="MIRAIDON"))
        with self.assertRaisesRegex(ValueError,"no native anchor"):
            self.result(replace(self.returned,initial_anchor="8028:15:30"))

    def test_league_victory_road_three_arcs_and_finale_are_not_aliases(self):
        r=self.result(self.returned)
        self.assertTrue(r["known_paldea_league"])
        self.assertFalse(r["victory_road_complete"])
        self.assertFalse(r["way_home_can_start"])
        self.assertFalse(r["original_area_zero_second_can_be_considered"])
        only=replace(self.returned,arcs=frozenset({"victory_road"}))
        self.assertFalse(self.result(only)["way_home_can_start"])
        allthree=replace(self.returned,arcs=qa.ARCS)
        self.assertTrue(self.result(allthree)["way_home_can_start"])
        self.assertFalse(self.result(allthree)["original_area_zero_second_can_be_considered"])
        self.assertTrue(self.result(replace(allthree,the_way_home_completed=True))["original_area_zero_second_can_be_considered"])
        with self.assertRaisesRegex(ValueError,"cannot replace"):
            self.result(replace(only,the_way_home_completed=True))

    def test_separate_kitakami_seal_does_not_change_the_pair(self):
        r=self.result(self.returned)
        self.assertFalse(r["kitakami_seal_seen"])
        with self.assertRaisesRegex(ValueError,"Kitakami"):
            self.result(replace(self.returned,kitakami_story_receipt=True))
        t=self.result(replace(self.returned,treasure_hunt_started=True,kitakami_story_receipt=True))
        self.assertTrue(t["kitakami_seal_seen"])
        self.assertEqual(t["counterpart"],r["counterpart"])
        self.assertFalse(t["way_home_can_start"])
        self.assertTrue(t["a04_unchanged"])

    def test_does_not_accept_real_activation_in_the_spec(self):
        from copy import deepcopy
        for key,v in (("live_anchor","fictional"),("gameplay_activation",True),
                      ("live_species_or_sprite_binding","placeholder")):
            x=deepcopy(self.spec)
            x["adaptation"][key]=v
            with self.assertRaisesRegex(ValueError,"asset/map activation"):
                qa.evaluate(x,self.returned)


if __name__=="__main__":
    unittest.main()
