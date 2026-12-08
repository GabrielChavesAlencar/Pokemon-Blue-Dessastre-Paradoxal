import unittest
from dataclasses import replace

from paldea_a07j_levincia_first_iono import (
    Evidence, Opponent, compare_detour, compare_gate, compare_roster,
)
from test_paldea_a07i_levincia_walksabout import OBSERVED as WALKABOUT


SCENE = "base_story_levincia_first_iono"
GATE_BEATS = (
    ("ask_if_ready", "levincia_reception"),
    ("yes", "player_at_reception"),
    ("escorted_to_battle_court", "levincia_gym_staff"),
    ("first_battle_stream_intro", "iono"),
    ("battle_started", "gym_leader_iono"),
)
TEAM = (
    Opponent("wattrel", 23, ("electric", "flying")),
    Opponent("bellibolt", 23, ("electric",)),
    Opponent("luxio", 23, ("electric",)),
    Opponent("mismagius", 24, ("ghost",), "electric"),
)


class IonoTests(unittest.TestCase):
    def test_reception_yes_and_stream_are_distinct_from_battle(self):
        expected = (Evidence.INCOMPLETE, Evidence.READY_OFFER, Evidence.ACCEPTED,
                    Evidence.COURT, Evidence.INTRO, Evidence.BATTLE)
        for n, evidence in enumerate(expected):
            with self.subTest(n=n):
                self.assertIs(compare_gate(SCENE, WALKABOUT, GATE_BEATS[:n]), evidence)

    def test_a07i_clear_alone_and_wrong_scenes_refuse_battle_gate(self):
        for history in (WALKABOUT[:-1], WALKABOUT[:4], (), WALKABOUT + (WALKABOUT[-1],)):
            self.assertIs(compare_gate(SCENE, history, GATE_BEATS), Evidence.UNKNOWN)
        for scene in ("postgame_iono_rematch", "levincia_gym_test", "iono_at_league_club"):
            self.assertIs(compare_gate(scene, WALKABOUT, GATE_BEATS), Evidence.UNKNOWN)
            self.assertIs(compare_roster(scene, TEAM), Evidence.UNKNOWN)

    def test_skips_and_indistinct_yes_responses_are_not_evidence(self):
        for path in (GATE_BEATS[1:], GATE_BEATS[:1] + GATE_BEATS[2:],
                     GATE_BEATS[:1] + (("yes", "player_on_stream"),) + GATE_BEATS[2:],
                     GATE_BEATS + GATE_BEATS[-1:]):
            self.assertIs(compare_gate(SCENE, WALKABOUT, path), Evidence.UNKNOWN)

    def test_known_detour_is_not_the_unseen_post_prompt_no_or_reload(self):
        detour = ("heal_after_clear", "return_before_first_challenge")
        self.assertIs(compare_detour("violet", WALKABOUT[:-1], detour),
                      Evidence.HEAL_AND_RETURN)
        self.assertIs(compare_detour("scarlet", WALKABOUT[:-1], detour), Evidence.UNKNOWN)
        self.assertIs(compare_detour("violet", WALKABOUT, detour), Evidence.UNKNOWN)
        self.assertIs(compare_detour("violet", WALKABOUT[:-1], ("reload_save",)),
                      Evidence.UNKNOWN)
        no = GATE_BEATS[:1] + (("no", "player_at_reception"),)
        self.assertIs(compare_gate(SCENE, WALKABOUT, no), Evidence.UNKNOWN)
        self.assertIs(compare_gate(SCENE, WALKABOUT, no + GATE_BEATS), Evidence.UNKNOWN)

    def test_two_recorded_middle_orders_and_prefixes(self):
        for trace in (TEAM, (TEAM[0], TEAM[2], TEAM[1], TEAM[3])):
            for n in range(4):
                self.assertIs(compare_roster(SCENE, trace[:n]), Evidence.INCOMPLETE)
            self.assertIs(compare_roster(SCENE, trace), Evidence.ROSTER)

    def test_wrong_levels_base_and_tera_types_refused(self):
        for trace in (
            TEAM[1:],
            TEAM[:2] + TEAM[1:2] + TEAM[-1:],
            (replace(TEAM[0], level=24),) + TEAM[1:],
            (replace(TEAM[0], base_types=("electric",)),) + TEAM[1:],
            TEAM[:-1] + (replace(TEAM[3], base_types=("electric",)),),
            TEAM[:-1] + (replace(TEAM[3], tera_observed=None),),
        ):
            self.assertIs(compare_roster(SCENE, trace), Evidence.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
