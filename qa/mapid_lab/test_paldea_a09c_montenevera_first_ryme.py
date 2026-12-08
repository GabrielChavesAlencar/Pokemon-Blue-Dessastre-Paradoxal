from dataclasses import replace
import unittest

import paldea_a09b_ryme_warmup as warm
import paldea_a09c_montenevera_first_ryme as gate
from test_paldea_a09b_ryme_warmup import started, report


class RymeEntry(unittest.TestCase):
    def setUp(self):
        self.initial = started()
        self.results = tuple(report(self.initial, i) for i in range(3))
        self.beats = (
            gate.Beat("montenevera:gym_reception", "warmup_result_acknowledged"),
            gate.Beat("montenevera:show_stage", "ryme_introduction"),
            gate.Beat("montenevera:show_stage", "gym_battle_selected"),
            gate.Beat("montenevera:first_ryme_gym_battle", "double_battle_begins"),
        )
        self.opening = frozenset({
            gate.Opponent("BANETTE", 41, ("GHOST",)),
            gate.Opponent("MIMIKYU", 41, ("GHOST", "FAIRY")),
        })
        self.houndstone = gate.Opponent("HOUNDSTONE", 41, ("GHOST",))
        self.toxtricity = gate.Opponent("TOXTRICITY", 42, ("ELECTRIC", "POISON"), "LOW_KEY", "GHOST")
        self.reserves = frozenset({self.houndstone, self.toxtricity})

    def compare(self, *, results=None, beats=None, opening=None, reserves=None,
                battle="first_montenevera_gym_battle", battle_format="double"):
        return gate.compares_entry(
            self.initial, self.results if results is None else results,
            self.beats if beats is None else beats,
            self.opening if opening is None else opening,
            self.reserves if reserves is None else reserves, battle=battle, battle_format=battle_format,
        )

    def test_accepts_three_proven_doubles_then_report_then_ryme(self):
        self.assertTrue(self.compare())

    def test_incomplete_stale_wrong_or_repeated_result_does_not_count(self):
        a, b, c = self.results
        for wrong in ((a, b), (a, c, b), (a, a, b, c), (a, b, c, c),
                      (a, b, replace(c, attempt=2)),
                      (a, b, replace(c, outcome=warm.Outcome.LOST))):
            self.assertFalse(self.compare(results=wrong))

    def test_no_shortcut_from_warmup_stage_or_other_choice(self):
        report, intro, choice, start = self.beats
        for wrong in ((intro, choice, start), (intro, report, choice, start),
                      (replace(report, scene="montenevera:stage_host"), intro, choice, start),
                      (report, intro, replace(choice, observation="rap_selected"), start)):
            self.assertFalse(self.compare(beats=wrong))

    def test_first_doubles_is_not_warmup_single_or_rematch(self):
        self.assertFalse(self.compare(battle_format="single"))
        for battle in ("mc_sledge_warmup", "ryme_rematch", "victory"):
            self.assertFalse(self.compare(battle=battle))

    def test_lead_pair_distinct_from_reserves_without_sides(self):
        self.assertTrue(self.compare(opening=frozenset(reversed(tuple(self.opening)))))
        banette = gate.Opponent("BANETTE", 41, ("GHOST",))
        mimikyu = gate.Opponent("MIMIKYU", 41, ("GHOST", "FAIRY"))
        self.assertFalse(self.compare(opening=frozenset({banette, self.houndstone}),
                                      reserves=frozenset({mimikyu, self.toxtricity})))

    def test_low_key_toxtricity_level_42_ghost_tera(self):
        for changed in (replace(self.toxtricity, form="AMPED"),
                        replace(self.toxtricity, visible_tera="ELECTRIC"),
                        replace(self.toxtricity, level=41)):
            self.assertFalse(self.compare(reserves=frozenset({self.houndstone, changed})))


if __name__ == "__main__":
    unittest.main(verbosity=2)
