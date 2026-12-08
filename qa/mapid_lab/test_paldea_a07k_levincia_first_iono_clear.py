import unittest
from dataclasses import replace

from paldea_a07k_levincia_first_iono_clear import Evidence, Observed, compare
from test_paldea_a07j_levincia_first_iono import GATE_BEATS, SCENE, WALKABOUT


POST = (
    Observed("victory_shown", "first_iono_battle", "player_won"),
    Observed("badge_presented", "iono", "levincia_electric_badge"),
    Observed("item_obtained", "in_game_message", "tm048_volt_switch"),
    Observed("postbattle_scene_shown", "scene", "levincia_gym_lobby"),
)


class IonoClearEvidenceTests(unittest.TestCase):
    def compare(self, post=POST, history=WALKABOUT, gate=GATE_BEATS, scene=SCENE):
        return compare(scene, history, gate, post)

    def test_known_prefix_marks_only_last_observed_beat(self):
        known = (Evidence.AWAITING_VICTORY, Evidence.VICTORY, Evidence.BADGE,
                 Evidence.TM, Evidence.LOBBY)
        for n, status in enumerate(known):
            with self.subTest(n=n):
                self.assertIs(self.compare(POST[:n]), status)

    def test_readiness_and_incomplete_prerequisites_cannot_prove_win(self):
        for idx in range(len(GATE_BEATS)):
            self.assertIs(self.compare(gate=GATE_BEATS[:idx]), Evidence.UNKNOWN)
        self.assertIs(self.compare(history=WALKABOUT[:-1]), Evidence.UNKNOWN)

    def test_wrong_outcome_or_wrong_battle_is_refused(self):
        for bad in (replace(POST[0], detail="player_lost"),
                    replace(POST[0], source="first_fan_battle"),
                    replace(POST[0], source="postgame_iono_rematch")):
            self.assertIs(self.compare((bad,) + POST[1:]), Evidence.UNKNOWN)
        self.assertIs(self.compare(scene="postgame_iono_rematch"), Evidence.UNKNOWN)

    def test_wrong_items_or_claiming_rewards_too_early_are_refused(self):
        for bad in (POST[1:], POST[:1] + POST[2:],
                    POST[:1] + (replace(POST[1], source="levincia_reception"),),
                    POST[:2] + (replace(POST[2], detail="tm066_volt_switch"),),
                    POST[:2] + (replace(POST[2], detail="tm048_other_move"),)):
            self.assertIs(self.compare(bad), Evidence.UNKNOWN)

    def test_duplicate_claims_are_denied_by_qa_without_mutating_history(self):
        for trace in (POST + POST, POST[:2] + POST[1:],
                      POST[:3] + POST[2:], POST + POST[-1:]):
            self.assertIs(self.compare(trace), Evidence.UNKNOWN)
        self.assertIs(self.compare(), Evidence.LOBBY)
        self.assertIs(self.compare(), Evidence.LOBBY)

    def test_lobby_scene_is_not_player_input_or_an_npc_gate(self):
        for claim in (replace(POST[3], detail="battle_court"),
                      Observed("input_restored_at_exact_frame", "scene", "levincia_gym_lobby"),
                      Observed("required_greeting", "npc", "geeta")):
            self.assertIs(self.compare(POST[:3] + (claim,)), Evidence.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
