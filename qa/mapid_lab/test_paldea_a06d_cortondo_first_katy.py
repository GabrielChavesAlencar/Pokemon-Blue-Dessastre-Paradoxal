import unittest

from paldea_a06d_cortondo_first_katy import Evidence, Opponent, compare_gate, compare_team
from test_paldea_a06c_cortondo_olive_test_gate import RUN as OLIVE_RUN, SHORTCUT


SCENE = "base_story_cortondo_first_katy"
OBSERVED = (
    ("readiness_asked", "cortondo_gym_reception"),
    ("yes_selected", "player_at_gym_reception"),
    ("court_escort_confirmed", "cortondo_gym_staff"),
    ("court_introduction", "katy"),
    ("first_battle_started", "gym_leader_katy"),
)
TEAM = (Opponent("nymble", 14, "bug"), Opponent("tarountula", 14, "bug"),
        Opponent("teddiursa", 15, "normal", "bug"))


class FirstKatyEvidenceTests(unittest.TestCase):
    def test_readiness_escort_intro_and_battle_separate(self):
        states = (Evidence.REPORTED, Evidence.PROMPT, Evidence.ACCEPTED,
                  Evidence.ESCORT, Evidence.INTRO, Evidence.BATTLE)
        for n, state in enumerate(states):
            with self.subTest(n=n):
                self.assertIs(compare_gate(SCENE, OLIVE_RUN, OBSERVED[:n]), state)

    def test_previous_olive_clear_only_does_not_count_as_report(self):
        for n in range(len(OLIVE_RUN)):
            with self.subTest(n=n):
                self.assertIs(compare_gate(SCENE, OLIVE_RUN[:n], OBSERVED), Evidence.UNKNOWN)
        path = OLIVE_RUN[:4] + SHORTCUT + OLIVE_RUN[4:]
        self.assertIs(compare_gate(SCENE, path, OBSERVED), Evidence.BATTLE)

    def test_no_skipping_choice_wrong_actor_or_duplicate_acceptance(self):
        wrongs = (
            OBSERVED[1:], OBSERVED[:1] + OBSERVED[2:],
            OBSERVED[:1] + (("yes_selected", "player_at_field"),) + OBSERVED[2:],
            OBSERVED[:2] + OBSERVED[1:],
            OBSERVED[:1] + (("no_selected", "player_at_gym_reception"),),
            OBSERVED[:2] + (("player_walked_to_court", "player"),) + OBSERVED[3:],
        )
        for wrong in wrongs:
            self.assertIs(compare_gate(SCENE, OLIVE_RUN, wrong), Evidence.UNKNOWN)

    def test_only_actual_battle_proves_the_captured_team(self):
        self.assertIs(compare_team(SCENE, OLIVE_RUN, OBSERVED[:-1], TEAM), Evidence.UNKNOWN)
        for n in range(len(TEAM)):
            self.assertIs(compare_team(SCENE, OLIVE_RUN, OBSERVED, TEAM[:n]), Evidence.PARTIAL_TEAM)
        self.assertIs(compare_team(SCENE, OLIVE_RUN, OBSERVED, TEAM), Evidence.TEAM)

    def test_wrong_level_type_or_intro_vivillon_are_not_team_evidence(self):
        for wrong in (
            (Opponent("vivillon", 14, "bug"),) + TEAM[1:],
            (TEAM[1], TEAM[0], TEAM[2]),
            TEAM[:2] + (Opponent("teddiursa", 14, "normal", "bug"),),
            TEAM[:2] + (Opponent("teddiursa", 15, "bug", "bug"),),
            TEAM[:2] + (Opponent("teddiursa", 15, "normal", "normal"),),
        ):
            self.assertIs(compare_team(SCENE, OLIVE_RUN, OBSERVED, wrong), Evidence.UNKNOWN)

    def test_other_battles_and_later_effects_are_outside_scope(self):
        for scene in ("cortondo_olive_roll_fan_battle", "katy_gym_rematch", "iono_gym"):
            self.assertIs(compare_gate(scene, OLIVE_RUN, OBSERVED), Evidence.UNKNOWN)
        for beat in ("badge_awarded", "save_written", "first_controllable_position"):
            self.assertIs(compare_gate(SCENE, OLIVE_RUN, OBSERVED + ((beat, ""),)),
                          Evidence.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
