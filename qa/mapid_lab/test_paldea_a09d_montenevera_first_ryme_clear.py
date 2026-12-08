from dataclasses import replace
import unittest

import paldea_a09c_montenevera_first_ryme as entry
import paldea_a09d_montenevera_first_ryme_clear as clear
from test_paldea_a09b_ryme_warmup import report, started


class RymeClear(unittest.TestCase):
    def setUp(self):
        self.session = started()
        self.rounds = tuple(report(self.session, i) for i in range(3))
        self.beats = (
            clear.Observation("montenevera:ryme_gym_clear", "badge_photo_presentation", "GHOST_BADGE"),
            clear.Observation("montenevera:ryme_gym_clear", "tm_receipt", "TM114_SHADOW_BALL"),
            clear.Observation("montenevera:gym_reception", "later_scene", "GYM_RECEPTION"),
        )

    def compare(self, *, rounds=None, entrance=entry.SCENE, battle="first_montenevera_gym_battle",
                fmt="double", outcome="ryme_defeated", observations=None):
        return clear.compares_first_win(
            self.session, self.rounds if rounds is None else rounds, entrance,
            entry.OPENING, entry.RESERVES, battle=battle, battle_format=fmt, outcome=outcome,
            observations=self.beats if observations is None else observations,
        )

    def test_proven_first_doubles_victory_and_later_lobby(self):
        self.assertTrue(self.compare())

    def test_refuse_incomplete_warmup_and_missing_separate_report(self):
        self.assertFalse(self.compare(rounds=self.rounds[:2]))
        self.assertFalse(self.compare(entrance=entry.SCENE[1:]))

    def test_not_another_battle_or_a_loss(self):
        for wrong in ("mc_sledge_warmup", "ryme_rematch", "rap"):
            self.assertFalse(self.compare(battle=wrong))
        for wrong in ("lost", "battle_started", "mc_sledge_defeated", None):
            self.assertFalse(self.compare(outcome=wrong))
        self.assertFalse(self.compare(fmt="single"))

    def test_badge_and_tm_exact(self):
        badge, tm, lobby = self.beats
        for wrong in ((replace(badge, detail="PSYCHIC_BADGE"), tm, lobby),
                      (badge, replace(tm, detail="TM120_PSYCHIC"), lobby),
                      (badge, replace(tm, detail="TM114_FACADE"), lobby)):
            self.assertFalse(self.compare(observations=wrong))

    def test_refuse_early_or_duplicate_awards_and_missing_return(self):
        badge, tm, lobby = self.beats
        for wrong in ((badge, tm), (tm, badge, lobby), (badge, lobby, tm),
                      (badge, badge, tm, lobby), (badge, tm, lobby, lobby), self.beats * 2):
            self.assertFalse(self.compare(observations=wrong))

    def test_not_a_stage_or_a_different_gym(self):
        badge, tm, lobby = self.beats
        for wrong in ("montenevera:show_stage", "montenevera:stage_host", "medali:gym_building_reception"):
            self.assertFalse(self.compare(observations=(badge, tm, replace(lobby, scene=wrong))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
