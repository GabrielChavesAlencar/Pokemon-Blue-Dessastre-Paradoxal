import unittest

from paldea_a06e_cortondo_first_katy_clear import Evidence, compare
from test_paldea_a06d_cortondo_first_katy import OBSERVED, OLIVE_RUN, SCENE, SHORTCUT


FINISH = (
    ("victory_shown", "first_katy_battle", "player_won"),
    ("badge_presented", "katy", "cortondo_bug_badge"),
    ("gym_clear_photo_shown", "cortondo", "player_and_katy_cake"),
    ("tm_obtained_shown", "in_game_message", "tm021_pounce"),
    ("post_reward_scene_shown", "cortondo_gym_lobby", "reception_counter"),
)


class FirstKatyClearTests(unittest.TestCase):
    def compare(self, finish=FINISH, olive=OLIVE_RUN, gate=OBSERVED, scene=SCENE):
        return compare(scene, olive, gate, finish)

    def test_observation_prefixes_advance_without_implying_the_next_beat(self):
        for n, state in enumerate((Evidence.AWAITING_WIN, Evidence.WIN, Evidence.BADGE,
                                   Evidence.PHOTO, Evidence.TM, Evidence.LOBBY)):
            with self.subTest(n=n):
                self.assertIs(self.compare(FINISH[:n]), state)

    def test_real_court_start_depends_on_olive_report_and_yes(self):
        self.assertIs(self.compare(olive=OLIVE_RUN[:-1]), Evidence.UNKNOWN)
        self.assertIs(self.compare(gate=OBSERVED[:-1]), Evidence.UNKNOWN)
        self.assertIs(self.compare(gate=OBSERVED[:1] + OBSERVED[2:]), Evidence.UNKNOWN)
        self.assertIs(self.compare(olive=OLIVE_RUN[:4] + SHORTCUT + OLIVE_RUN[4:]),
                      Evidence.LOBBY)

    def test_loss_fan_and_rematch_do_not_support_rewards(self):
        for marker in (("victory_shown", "first_katy_battle", "player_lost"),
                       ("victory_shown", "olive_trainer_battle", "player_won"),
                       ("victory_shown", "katy_rematch", "player_won")):
            self.assertIs(self.compare((marker,) + FINISH[1:]), Evidence.UNKNOWN)
        self.assertIs(self.compare(scene="cortondo_postgame_rematch"), Evidence.UNKNOWN)

    def test_correct_reward_order_and_photo_not_an_inventory_item(self):
        for trace in (
            FINISH[1:], FINISH[:1] + FINISH[2:], FINISH[:2] + FINISH[3:],
            FINISH[:2] + (("item_obtained", "katy", "cake"),) + FINISH[2:],
            FINISH[:3] + (("tm_obtained_shown", "in_game_message", "tm048_volt_switch"),),
            FINISH[:3] + (("tm_obtained_shown", "in_game_message", "tm021_other_move"),),
        ):
            self.assertIs(self.compare(trace), Evidence.UNKNOWN)

    def test_duplicate_claims_rejected_without_mutation(self):
        for trace in (FINISH + FINISH, FINISH[:2] + FINISH[1:],
                      FINISH[:4] + FINISH[3:]):
            self.assertIs(self.compare(trace), Evidence.UNKNOWN)
        self.assertIs(self.compare(), Evidence.LOBBY)
        self.assertIs(self.compare(), Evidence.LOBBY)

    def test_lobby_landmark_only_not_exact_control_or_required_greeting(self):
        for claim in (("post_reward_scene_shown", "cortondo_battle_court", "court_lines"),
                      ("control_restored", "cortondo_gym_lobby", "first_free_step"),
                      ("required_greeting", "cortondo_gym_lobby", "nemona")):
            self.assertIs(self.compare(FINISH[:4] + (claim,)), Evidence.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
