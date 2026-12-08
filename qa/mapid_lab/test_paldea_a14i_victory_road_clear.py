import unittest

import paldea_a14h_first_champion_nemona as nemona
import paldea_a14i_victory_road_clear as qa
from test_paldea_a14h_first_champion_nemona import rank_from

FIRST_NEMONA = dict(rank=rank_from("QUAXLY", "DUCKLING"), handoff=nemona.BATTLE,
                    roster=nemona.DANAMIC_TRACE)


class VictoryRoadClear(unittest.TestCase):
    def check(self, post_battle=qa.CLEAR, first_nemona=FIRST_NEMONA, later_scene=None):
        return qa.compare(first_nemona=first_nemona, post_battle=post_battle, later_scene=later_scene)

    def test_explicit_clear_is_distinct_from_win(self):
        self.assertIs(self.check(qa.WIN), qa.Decision.WIN_ONLY)
        self.assertIs(self.check(), qa.Decision.ROUTE_CLEAR_WITNESSED)

    def test_no_marker_from_rank_appointment_or_plaza_intro_alone(self):
        intro = {**FIRST_NEMONA, "handoff": nemona.INTRO, "roster": ()}
        rank_only = {**FIRST_NEMONA, "handoff": (), "roster": ()}
        for first_nemona in (intro, rank_only):
            self.assertIs(self.check(first_nemona=first_nemona), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(("rank_recognized_after_geeta",)), qa.Decision.UNVERIFIED)

    def test_story_marker_requires_correct_first_win_and_observed_sequence(self):
        for trace in (qa.CLEAR[1:], qa.CLEAR[:-1], qa.CLEAR[::-1],
                      ("first_champion_nemona_lost_in_mesagoza", *qa.CLEAR[1:]),
                      ("academy_nemona_won", *qa.CLEAR[1:]),
                      (*qa.CLEAR, qa.CLEAR[-1])):
            self.assertIs(self.check(trace), qa.Decision.UNVERIFIED)

    def test_later_scene_is_neither_required_nor_proof_of_auto_return(self):
        for scene in qa.LATER_SCENES:
            self.assertIs(self.check(later_scene=scene), qa.Decision.ROUTE_CLEAR_WITH_LATER_SCENE)
            self.assertIs(self.check(qa.WIN, later_scene=scene), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(later_scene="forced_return_tile"), qa.Decision.UNVERIFIED)

    def test_unknown_middle_order_does_not_choke_verified_story_result(self):
        roster = (*nemona.DANAMIC_TRACE[:-1], nemona.QUAQUAVAL)
        evidence = dict(rank=rank_from("SPRIGATITO", "GRASS_CAT"), handoff=nemona.BATTLE, roster=roster)
        self.assertIs(self.check(first_nemona=evidence), qa.Decision.ROUTE_CLEAR_WITNESSED)

    def test_no_item_save_area_zero_postgame_or_repeat_inference(self):
        for extra in ("inventory_award", "mandatory_save", "area_zero_unlocked", "postgame_started",
                      "first_controllable_tile", "nemona_second_battle"):
            self.assertIs(self.check((*qa.CLEAR, extra)), qa.Decision.UNVERIFIED)
