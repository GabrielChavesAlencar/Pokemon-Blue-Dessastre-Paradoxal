from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a10b_glaseado_trial_rules as slope
import paldea_a10c_glaseado_first_grusha as gate
from test_paldea_a10b_glaseado_trial_rules import GATES


class FirstGrusha(unittest.TestCase):
    def setUp(self):
        self.trial = slope.start(slope.Context.GYM_STARTER, enrolled=True,
                                 ride="MIRAIDON", token="fixture-run", gate_manifest=GATES)
        self.report = slope.Report(self.trial.token, True, 81_123,
                                   tuple(zip(GATES, (True, False, True))))
        self.beats = (
            gate.Beat("glaseado:gym_reception", "slope_result_acknowledged"),
            gate.Beat("glaseado:gym_court", "grusha_introduction"),
            gate.Beat("glaseado:first_grusha_gym_battle", "battle_begins"),
        )
        self.roster = (
            gate.Opponent("FROSMOTH", 47, ("ICE", "BUG")),
            gate.Opponent("BEARTIC", 47, ("ICE",)),
            gate.Opponent("CETITAN", 47, ("ICE",)),
            gate.Opponent("ALTARIA", 48, ("DRAGON", "FLYING"), "ICE"),
        )

    def compare(self, *, report=None, context=slope.Context.GYM_FINISH, beats=None,
                roster=None, battle="first_glaseado_gym_battle"):
        return gate.compares_entry(
            self.trial, context, self.report if report is None else report,
            self.beats if beats is None else beats, self.roster if roster is None else roster,
            battle=battle,
        )

    def test_a10b_finish_then_separate_report_then_first_fight(self):
        self.assertTrue(self.compare())

    def test_unverified_and_late_scores_are_not_entry_evidence(self):
        for ms in (85_000, 86_123):
            self.assertFalse(self.compare(report=replace(self.report, elapsed_ms=ms)))
        self.assertFalse(self.compare(report=replace(self.report, token="other-run")))

    def test_replay_and_old_consumed_report_do_not_count(self):
        self.assertFalse(self.compare(context=slope.Context.REPLAY))
        self.trial = slope.finish(self.trial, slope.Context.GYM_FINISH, self.report)
        self.assertFalse(self.compare())

    def test_reject_finish_line_in_lieu_of_reception_and_rematch(self):
        report, intro, fight = self.beats
        for wrong in ((intro, fight), (intro, report, fight),
                      (replace(report, scene="glaseado:gym_finish"), intro, fight)):
            self.assertFalse(self.compare(beats=wrong))
        for battle in ("grusha_postgame_rematch", "post_gym_slope_replay", "grusha_defeated"):
            self.assertFalse(self.compare(battle=battle))

    def test_exact_observed_team_and_order(self):
        for group in permutations(self.roster):
            self.assertIs(self.compare(roster=group), group == self.roster)
        self.assertFalse(self.compare(roster=self.roster[:-1]))

    def test_altaria_base_and_tera_typing_and_levels_are_distinct(self):
        a, b, c, ace = self.roster
        for wrong in ((replace(a, level=47.0), b, c, ace),
                      (a, b, replace(c, level=48), ace),
                      (a, b, c, replace(ace, native_types=("ICE",))),
                      (a, b, c, replace(ace, visible_tera="DRAGON"))):
            self.assertFalse(self.compare(roster=wrong))


if __name__ == "__main__":
    unittest.main(verbosity=2)
