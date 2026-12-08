import unittest

from paldea_a06c_cortondo_olive_test_gate import Evidence, compare


SCENE = "base_story_cortondo_first_olive_roll"
RUN = (
    ("gym_test_registered", "cortondo_gym_reception"),
    ("start_offered", "north_field_staff"),
    ("start_accepted", "player_at_field"),
    ("olive_rolled", "oversized_olive_ball"),
    ("entered_goal", "oversized_olive_ball"),
    ("field_staff_declared_clear", "north_field_staff"),
    ("result_acknowledged", "cortondo_gym_reception"),
)
SHORTCUT = (("trainer_shortcuts_used", "olive_roll_course"),)


class OliveRollEvidenceTests(unittest.TestCase):
    def test_goal_field_approval_and_reception_are_distinct(self):
        for n in range(5):
            self.assertIs(compare(SCENE, RUN[:n]), Evidence.IN_PROGRESS)
        for n, evidence in enumerate((Evidence.GOAL, Evidence.FIELD_CONFIRMED,
                                      Evidence.REPORTED), 5):
            self.assertIs(compare(SCENE, RUN[:n]), evidence)

    def test_shortcuts_optional_and_not_a_completion(self):
        self.assertIs(compare(SCENE, RUN), Evidence.REPORTED)
        self.assertIs(compare(SCENE, RUN[:4] + SHORTCUT), Evidence.IN_PROGRESS)
        self.assertIs(compare(SCENE, RUN[:4] + SHORTCUT + RUN[4:]), Evidence.REPORTED)

    def test_only_the_observed_ball_in_the_goal_counts(self):
        for wrong in (("entered_goal", "player_avatar"), ("entered_goal", "smoliv"),
                      ("near_goal", "oversized_olive_ball"), ("entered_goal", "other_ball")):
            self.assertIs(compare(SCENE, RUN[:4] + (wrong,) + RUN[5:]), Evidence.UNKNOWN)

    def test_no_start_without_registration_or_field_yes(self):
        for wrong in (RUN[1:], RUN[:2] + RUN[3:],
                      RUN[:2] + (("start_declined", "player_at_field"),) + RUN[3:]):
            self.assertIs(compare(SCENE, wrong), Evidence.UNKNOWN)

    def test_off_route_early_and_duplicate_claims_fail_qa(self):
        for wrong in (RUN[:4] + RUN[5:], RUN[:5] + RUN[6:],
                      RUN[:-1] + (("result_acknowledged", "north_field_staff"),),
                      RUN + RUN[-1:], RUN[:4] + SHORTCUT + SHORTCUT + RUN[4:],
                      RUN[:2] + SHORTCUT + RUN[2:]):
            self.assertIs(compare(SCENE, wrong), Evidence.UNKNOWN)

    def test_other_trials_repeat_course_or_battle_do_not_pass(self):
        for wrong_scene in ("artazon_sunflora", "postclear_timed_olive_roll",
                            "cortondo_katy_battle"):
            self.assertIs(compare(wrong_scene, RUN), Evidence.UNKNOWN)
        self.assertIs(compare(SCENE, RUN + (("battle_started", "katy"),)), Evidence.UNKNOWN)
        self.assertIs(compare(SCENE, list(RUN)), Evidence.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
