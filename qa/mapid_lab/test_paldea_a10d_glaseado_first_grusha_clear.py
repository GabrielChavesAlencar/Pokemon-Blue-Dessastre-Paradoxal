from dataclasses import replace
import unittest

import paldea_a10b_glaseado_trial_rules as slope
import paldea_a10c_glaseado_first_grusha as entry
import paldea_a10d_glaseado_first_grusha_clear as clear
from test_paldea_a10b_glaseado_trial_rules import launch, report


class GrushaClear(unittest.TestCase):
    def setUp(self):
        self.trial = launch()
        self.result = report(self.trial, 81_123, (True, False, True))
        self.beats = (
            clear.Observation("glaseado:grusha_gym_clear", "badge_photo_presentation", "ICE_BADGE"),
            clear.Observation("glaseado:grusha_gym_clear", "tm_receipt", "TM124_ICE_SPINNER"),
            clear.Observation("glaseado:gym_reception", "later_scene", "GYM_RECEPTION"),
        )

    def compare(self, *, observations=None, context=slope.Context.GYM_FINISH, result=None,
                entrance=entry.SCENE, battle="first_glaseado_gym_battle", outcome="grusha_defeated"):
        return clear.compares_first_win(
            self.trial, context, self.result if result is None else result,
            entrance, entry.ROSTER, battle=battle, outcome=outcome,
            observations=self.beats if observations is None else observations,
        )

    def test_first_win_awards_then_reception(self):
        self.assertTrue(self.compare())

    def test_unresolved_equal_score_and_missing_reception_never_prove_victory(self):
        self.assertFalse(self.compare(result=replace(self.result, elapsed_ms=85_000)))
        self.assertFalse(self.compare(entrance=entry.SCENE[1:]))
        self.assertFalse(self.compare(context=slope.Context.REPLAY))

    def test_not_for_rematch_race_or_loss(self):
        for battle in ("grusha_postgame_rematch", "post_gym_slope_replay", "gym_test"):
            self.assertFalse(self.compare(battle=battle))
        for outcome in ("lost", "grusha_started", "slope_passed", None):
            self.assertFalse(self.compare(outcome=outcome))

    def test_exact_badge_and_tm(self):
        badge, tm, lobby = self.beats
        for wrong in ((replace(badge, detail="GHOST_BADGE"), tm, lobby),
                      (badge, replace(tm, detail="TM114_SHADOW_BALL"), lobby),
                      (badge, replace(tm, detail="TM124_ICE_BEAM"), lobby)):
            self.assertFalse(self.compare(observations=wrong))

    def test_no_early_partial_or_duplicate_award(self):
        b, t, l = self.beats
        for wrong in ((b,), (b, t), (t, b, l), (b, l, t), (b, b, t, l), self.beats * 2):
            self.assertFalse(self.compare(observations=wrong))

    def test_gym_reception_is_not_slope_or_different_city(self):
        b, t, l = self.beats
        for scene in ("glaseado:gym_finish", "glaseado:gym_court", "montenevera:gym_reception"):
            self.assertFalse(self.compare(observations=(b, t, replace(l, scene=scene))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
