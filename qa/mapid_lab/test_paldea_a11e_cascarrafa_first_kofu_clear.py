from dataclasses import replace
import unittest

import paldea_a11d_cascarrafa_first_kofu as entry
import paldea_a11e_cascarrafa_first_kofu_clear as clear
from test_paldea_a11c_kofu_tutorial import CANONICAL


class KofuClear(unittest.TestCase):
    def setUp(self):
        self.awards = (
            clear.Observation("cascarrafa:kofu_gym_clear", "badge_photo_presentation", "WATER_BADGE"),
            clear.Observation("cascarrafa:kofu_gym_clear", "tm_receipt", "TM022_CHILLING_WATER"),
            clear.Observation("cascarrafa:gym_lobby_reception", "later_scene", "GYM_RECEPTION"),
        )

    def compare(self, *, observations=None, receipts=CANONICAL,
                battle="first_cascarrafa_gym_battle", outcome="kofu_defeated",
                roster=entry.ROSTER):
        return clear.compares_first_win(
            receipts, entry.SCENE, roster, battle=battle, outcome=outcome,
            observations=self.awards if observations is None else observations,
        )

    def test_first_win_awards_before_lobby(self):
        self.assertTrue(self.compare())

    def test_reject_missing_reception_and_wrong_roster(self):
        self.assertFalse(self.compare(receipts=CANONICAL[:-1]))
        self.assertFalse(self.compare(roster=entry.ROSTER[:-1]))

    def test_reject_loss_hugo_and_rematch(self):
        for battle in ("hugo_trial", "auction_test", "postgame_rematch"):
            self.assertFalse(self.compare(battle=battle))
        for outcome in ("lost", "first_battle_started", "hugo_defeated", None):
            self.assertFalse(self.compare(outcome=outcome))

    def test_reject_wrong_prizes(self):
        badge, tm, lobby = self.awards
        self.assertFalse(self.compare(observations=(replace(badge, detail="GRASS_BADGE"), tm, lobby)))
        self.assertFalse(self.compare(observations=(badge, replace(tm, detail="TM021_POUNCE"), lobby)))
        self.assertFalse(self.compare(observations=(badge, replace(tm, detail="TM022_TRAILBLAZE"), lobby)))

    def test_reject_missing_premature_and_duplicate_steps(self):
        badge, tm, lobby = self.awards
        for seq in ((badge, tm), (tm, badge, lobby), (badge, lobby, tm),
                    (badge, badge, tm, lobby), (badge, tm, lobby, lobby), self.awards * 2):
            self.assertFalse(self.compare(observations=seq))

    def test_reject_other_return_sites(self):
        badge, tm, lobby = self.awards
        for site in ("porto_marinada:market", "cascarrafa:gym_court", "artazon:gym_lobby_desk"):
            self.assertFalse(self.compare(observations=(badge, tm, replace(lobby, scene=site))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
