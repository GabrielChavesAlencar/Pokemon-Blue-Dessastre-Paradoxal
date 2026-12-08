from dataclasses import replace
import unittest

import paldea_a08c_medali_secret_order as order
import paldea_a08d_medali_first_larry as entry
import paldea_a08e_medali_first_larry_clear as clear
from test_paldea_a08c_medali_secret_order import SIGNATURE


class LarryClear(unittest.TestCase):
    def setUp(self):
        self.observations = (
            clear.Observation("medali:treasure_eatery_clear", "badge_meal_photo_presentation", "NORMAL_BADGE"),
            clear.Observation("medali:treasure_eatery_clear", "tm_receipt", "TM025_FACADE"),
            clear.Observation("medali:gym_building_reception", "later_scene", "GYM_RECEPTION"),
        )

    def compare(self, *, scenes=None, choices=SIGNATURE, entrance=entry.SCENE,
                battle="first_medali_gym_battle", outcome="larry_defeated"):
        return clear.compares_first_win(
            order.Phase.TEST_OPEN, order.Mode.SECRET_ORDER, choices, order.Mode.FOLLOWUP,
            entrance, entry.ROSTER, battle=battle, outcome=outcome,
            observations=self.observations if scenes is None else scenes,
        )

    def test_first_victory_then_presentations_then_later_reception(self):
        self.assertTrue(self.compare())

    def test_reject_order_pass_or_wrong_battle_as_victory(self):
        for result in ("order_accepted", "battle_begins", "lost", "nemona_defeated", None):
            self.assertFalse(self.compare(outcome=result))
        for other in ("larry_elite_four", "larry_postgame_rematch", "eatery_order"):
            self.assertFalse(self.compare(battle=other))

    def test_cannot_skip_secret_order_or_restaurant_counter(self):
        self.assertFalse(self.compare(choices=(*SIGNATURE[:3], "nothing")))
        self.assertFalse(self.compare(entrance=(entry.SCENE[0], *entry.SCENE[2:])))

    def test_wrong_awards_are_not_the_first_larry_rewards(self):
        badge, tm, lobby = self.observations
        for wrong in (
            (replace(badge, detail="FLYING_BADGE"), tm, lobby),
            (replace(badge, kind="ordinary_meal_order"), tm, lobby),
            (badge, replace(tm, detail="TM171_TERA_BLAST"), lobby),
            (badge, replace(tm, detail="TM025_CHILLING_WATER"), lobby),
        ):
            self.assertFalse(self.compare(scenes=wrong))

    def test_reject_early_incomplete_and_duplicate_awards(self):
        badge, tm, lobby = self.observations
        for wrong in ((badge, tm), (tm, badge, lobby), (badge, lobby, tm),
                      (badge, badge, tm, lobby), (badge, tm, tm, lobby),
                      self.observations * 2):
            self.assertFalse(self.compare(scenes=wrong))

    def test_later_gym_reception_is_not_the_eatery_counter(self):
        badge, tm, lobby = self.observations
        for scene in ("medali:treasure_eatery_counter", "medali:treasure_eatery_court",
                      "cascarrafa:gym_lobby_reception"):
            self.assertFalse(self.compare(scenes=(badge, tm, replace(lobby, scene=scene))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
