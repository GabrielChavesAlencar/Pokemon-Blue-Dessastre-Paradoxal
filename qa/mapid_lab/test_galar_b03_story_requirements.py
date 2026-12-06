from dataclasses import replace
import unittest

from galar_b03_story_requirements import CLOSED_SCOPE, NAMES, STAGES, assess, template


class StoryRequirements(unittest.TestCase):
    def setUp(self):
        self.seq=[template(stage) for stage in STAGES]

    def test_source_sequence_only_and_actually_no_gate_or_actor_is_bound(self):
        r=assess(self.seq)
        self.assertEqual(r["fixture_observed"],list(NAMES))
        self.assertTrue(all(not missing for missing in r["modeled_missing_prerequisites"].values()))
        self.assertEqual(r["production_openings"],dict.fromkeys(CLOSED_SCOPE,False))
        self.assertEqual(r["actor_assets_bound"]+r["events_built"]+r["grants"]+r["game_files_touched"],0)
        self.assertFalse(r["native"] or r["integrated"])

    def test_bede_loss_or_cancel_cannot_pass_route04_and_retry_can_supply_fixture_receipt(self):
        for result in ("loss","cancel","run","marker_seen","save_reopened"):
            bad=replace(self.seq[2],outcome=result)
            with self.subTest(result=result):
                r=assess(self.seq[:2]+[bad]+self.seq[3:4])
                self.assertEqual(r["classification"][-2:],["outcome_not_a_completion","out_of_order"])
                self.assertEqual(r["modeled_missing_prerequisites"]["Mine_exit_north_prior_story"],["bede_mine_victory"])
        revived=assess(self.seq[:2]+[replace(self.seq[2],outcome="loss")]+self.seq[2:4])
        self.assertEqual(revived["modeled_missing_prerequisites"]["R04_return_to_Mine_prior_story"],[])
        self.assertFalse(revived["production_openings"]["Mine_north"])

    def test_same_bede_actor_from_second_mine_or_later_site_cannot_supply_receipt(self):
        for altered in (replace(self.seq[2],map_context=7027),
                        replace(self.seq[2],witness=("Hop",)),
                        replace(self.seq[2],place="Wyndon"),
                        replace(self.seq[2],kind="scene")):
            r=assess(self.seq[:2]+[altered])
            self.assertEqual(r["classification"][-1],"wrong_source_identity_or_place")
            self.assertEqual(r["fixture_observed"],list(NAMES[:2]))

    def test_route04_scene_before_arrival_cannot_be_used_later(self):
        r=assess(self.seq[:3]+[self.seq[4],self.seq[3],self.seq[5]])
        self.assertEqual(r["classification"][-3:],["out_of_order","would_accept_in_fixture","out_of_order"])
        self.assertEqual(r["modeled_missing_prerequisites"]["R04_to_Turffield_prior_story"],["milo_wooloo_scene"])

    def test_milo_arrival_story_is_not_a_badge_or_fight(self):
        r=assess(self.seq[:4]+[replace(self.seq[4],kind="battle",outcome="win"),self.seq[5]])
        self.assertEqual(r["classification"][-2:],["wrong_source_identity_or_place","out_of_order"])
        self.assertFalse(r["production_openings"]["Turffield_east_R05"])

    def test_sonia_cannot_be_replaced_by_view_approach_hop_or_yamper(self):
        bad=replace(self.seq[8],outcome="marker_seen")
        r=assess(self.seq[:7]+[self.seq[8],self.seq[7],bad])
        self.assertEqual(r["classification"][-3:],["out_of_order","would_accept_in_fixture","outcome_not_a_completion"])
        self.assertEqual(r["modeled_missing_prerequisites"]["Turffield_stadium_prior_story"],["sonia_geoglyph_story"])
        self.assertFalse(r["production_openings"]["Turffield_stadium"])

    def test_cross_region_other_case_unowned_visitors_legacy_cannot_receive_progress(self):
        for overrides in ({"region":"hoenn"},{"probe":"production"},{"mode":"visitor"},{"mode":"legacy"},
                          {"case":"disposable-fixture-B"}):
            r=assess(replace(s,**overrides) for s in self.seq)
            self.assertEqual(r["fixture_observed"],[])
            self.assertEqual(set(r["classification"]),{"outside_owned_disposable_case"})
        with self.assertRaisesRegex(ValueError,"disposable model"):
            assess(self.seq,case="product")

    def test_replayed_observation_does_not_add_progress_or_reward(self):
        r=assess(self.seq[:4]+[self.seq[2],self.seq[3]]+self.seq[4:]+[self.seq[8]])
        self.assertEqual(r["classification"].count("replay_no_new_receipt"),3)
        self.assertEqual(len(r["fixture_observed"]),len(NAMES))
        self.assertEqual(r["grants"],0)

    def test_motostoke_stadium_cannot_be_aliased_to_an_exterior_or_guessed_id(self):
        for fake in (7002,7098):
            r=assess([replace(self.seq[0],map_context=fake),self.seq[1]])
            self.assertEqual(r["classification"],["wrong_source_identity_or_place","out_of_order"])
            self.assertEqual(r["fixture_observed"],[])

    def test_route5_and_auxiliary_cliff_remain_hard_closed_even_after_all_observations(self):
        r=assess(self.seq)
        for key in ("Turffield_east_R05","Mine_auxiliary_cliff","Turffield_center"):
            self.assertFalse(r["production_openings"][key])


if __name__=="__main__":
    unittest.main(verbosity=2)
