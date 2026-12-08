from dataclasses import replace
import unittest

import paldea_a12b_dendra_esp as esp
import paldea_a12e_alfornada_first_tulip as entry
import paldea_a12f_alfornada_first_tulip_clear as clear
from test_paldea_a12b_dendra_esp import EVENTS, started


class TulipClear(unittest.TestCase):
    def setUp(self):
        self.passed = started()
        for step in EVENTS[:4]:
            self.passed = step(self.passed)
        self.obs = (
            clear.Observation("alfornada:tulip_gym_clear", "badge_presentation", "PSYCHIC_BADGE",
                              photo="TULIP_VICTORY_PHOTO"),
            clear.Observation("alfornada:tulip_gym_clear", "tm_receipt", "TM120_PSYCHIC"),
            clear.Observation("alfornada:gym_reception", "later_scene", "GYM_RECEPTION"),
        )

    def compare(self, *, observations=None, at=esp.Context.RECEPTION, entrance=entry.SCENE,
                roster=entry.OBSERVED_ROSTERS[0], battle="first_alfornada_gym_battle",
                outcome="tulip_defeated"):
        return clear.compares_first_win(
            self.passed, at, entrance, roster, battle=battle, outcome=outcome,
            observations=self.obs if observations is None else observations,
        )

    def test_rewards_after_either_observed_first_battle_order(self):
        for roster in entry.OBSERVED_ROSTERS:
            self.assertTrue(self.compare(roster=roster))

    def test_wrong_context_rematch_loss_or_trainer_win_are_not_tulip_victory(self):
        self.assertFalse(self.compare(at=esp.Context.DENDRA))
        self.assertFalse(self.compare(entrance=entry.SCENE[1:]))
        for battle in ("tulip_rematch", "emily_trial", "rafael_trial"):
            self.assertFalse(self.compare(battle=battle))
        for outcome in ("lost", "esp_approved", "tulip_battle_begins", None):
            self.assertFalse(self.compare(outcome=outcome))

    def test_badge_exact_photo_is_not_an_item_and_tm_title_exact(self):
        badge, tm, lobby = self.obs
        for invalid in ((replace(badge, detail="GHOST_BADGE"), tm, lobby),
                        (replace(badge, detail="TULIP_VICTORY_PHOTO", photo=None), tm, lobby),
                        (replace(badge, photo=None), replace(tm, photo=badge.photo), lobby),
                        (badge, replace(tm, detail="TM120_SHADOW_BALL"), lobby),
                        (badge, replace(tm, detail="TM114_SHADOW_BALL"), lobby)):
            self.assertFalse(self.compare(observations=invalid))

    def test_no_missing_early_or_duplicated_rewards(self):
        b, t, l = self.obs
        for invalid in ((b,), (b, t), (t, b, l), (b, l, t), (b, b, t, l),
                        (b, t, l, l), self.obs * 2):
            self.assertFalse(self.compare(observations=invalid))

    def test_court_and_training_ground_are_not_the_gym_reception(self):
        b, t, l = self.obs
        for scene in ("alfornada:gym_court", "alfornada:observatory_dendra", "medali:gym_building_reception"):
            self.assertFalse(self.compare(observations=(b, t, replace(l, scene=scene))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
