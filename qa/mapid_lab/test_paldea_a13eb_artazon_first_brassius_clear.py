from dataclasses import replace
import unittest

import paldea_a13ea_artazon_first_brassius as entry
import paldea_a13eb_artazon_first_brassius_clear as clear
from test_paldea_a13ea_artazon_first_brassius import states


class FirstBrassiusClear(unittest.TestCase):
    def setUp(self):
        self.report = states()[-1]
        self.obs = (
            clear.Observation("artazon:brassius_gym_clear", "badge_photo_presentation", "GRASS_BADGE"),
            clear.Observation("artazon:brassius_gym_clear", "tm_receipt", "TM020_TRAILBLAZE"),
            clear.Observation("artazon:gym_lobby_desk", "later_scene", "GYM_RECEPTION"),
        )

    def compare(self, obs=None, *, battle="first_gym_battle", outcome="brassius_defeated",
                roster=entry.ROSTER):
        return clear.compares_first_win(
            self.report, entry.SCENE, roster, battle=battle, outcome=outcome,
            observations=self.obs if obs is None else obs,
        )

    def test_first_win_and_later_reception(self):
        self.assertTrue(self.compare())

    def test_only_distinct_first_battle_and_a_win(self):
        for battle in ("postgame_rematch", "sunflora_battle", "first_iono_battle"):
            self.assertFalse(self.compare(battle=battle))
        for outcome in ("lost", "battle_begins", "fled", "katy_defeated", None):
            self.assertFalse(self.compare(outcome=outcome))
        self.assertFalse(self.compare(roster=entry.ROSTER[:-1]))

    def test_lawn_return_is_not_the_required_gym_report(self):
        self.report = states()[-2]
        self.assertFalse(self.compare())

    def test_missing_premature_or_duplicate_beats(self):
        badge, tm, lobby = self.obs
        for variant in ((), (badge,), (badge, tm), (tm, badge, lobby),
                        (badge, lobby, tm), (badge, badge, tm, lobby),
                        (badge, tm, tm, lobby), self.obs * 2):
            self.assertFalse(self.compare(variant))

    def test_badge_and_tm_are_not_interchangeable(self):
        badge, tm, lobby = self.obs
        for variant in (
            (replace(badge, detail="BUG_BADGE"), tm, lobby),
            (replace(badge, kind="badge_only"), tm, lobby),
            (badge, replace(tm, detail="TM021_POUNCE"), lobby),
            (badge, replace(tm, detail="TM020_POUNCE"), lobby),
        ):
            self.assertFalse(self.compare(variant))

    def test_other_location_is_not_the_later_artazon_reception(self):
        badge, tm, lobby = self.obs
        for scene in ("artazon:court_by_windmill", "artazon:sunflora_lawn", "cortondo:gym_lobby_desk"):
            self.assertFalse(self.compare((badge, tm, replace(lobby, scene=scene))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
