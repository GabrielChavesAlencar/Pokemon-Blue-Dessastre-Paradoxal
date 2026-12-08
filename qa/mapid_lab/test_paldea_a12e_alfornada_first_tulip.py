from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a12b_dendra_esp as esp
import paldea_a12e_alfornada_first_tulip as gate
from test_paldea_a12b_dendra_esp import EVENTS, started


class TulipEntry(unittest.TestCase):
    def setUp(self):
        self.approved = started()
        for step in EVENTS[:4]:
            self.approved = step(self.approved)
        self.beats = (
            gate.Beat("alfornada:gym_reception", "esp_result_acknowledged"),
            gate.Beat("alfornada:gym_court", "tulip_introduction"),
            gate.Beat("alfornada:first_tulip_gym_battle", "battle_begins"),
        )
        self.farigiraf = gate.Opponent("FARIGIRAF", 44, ("NORMAL", "PSYCHIC"))
        self.gardevoir = gate.Opponent("GARDEVOIR", 44, ("PSYCHIC", "FAIRY"))
        self.espathra = gate.Opponent("ESPATHRA", 44, ("PSYCHIC",))
        self.florges = gate.Opponent("FLORGES", 45, ("FAIRY",), "RED_FLOWER", "PSYCHIC")
        self.reference = (self.farigiraf, self.gardevoir, self.espathra, self.florges)

    def compare(self, *, passed=None, at=esp.Context.RECEPTION, beats=None, roster=None,
                battle="first_alfornada_gym_battle"):
        return gate.compares_entry(
            self.approved if passed is None else passed, at, self.beats if beats is None else beats,
            self.reference if roster is None else roster, battle=battle,
        )

    def test_observatory_completion_then_receipt_then_first_battle(self):
        self.assertTrue(self.compare())

    def test_dendra_results_and_replay_cannot_replace_gym_report(self):
        for source in (esp.Context.DENDRA, esp.Context.REPLAY_STANDARD, esp.Context.REPLAY_KNOCKOUT):
            self.assertFalse(self.compare(at=source))
        earlier = started()
        for step in EVENTS[:3]:
            earlier = step(earlier)
        self.assertFalse(self.compare(passed=earlier))
        self.assertFalse(self.compare(passed=esp.report_success(self.approved, esp.Context.RECEPTION)))

    def test_requires_gym_acknowledgement_before_intro_and_fight(self):
        report, intro, fight = self.beats
        for invalid in ((intro, fight), (intro, report, fight), (report, intro, intro, fight)):
            self.assertFalse(self.compare(beats=invalid))

    def test_two_middle_orders_without_changing_opening_or_ace(self):
        accepted = {
            self.reference,
            (self.farigiraf, self.espathra, self.gardevoir, self.florges),
        }
        for group in permutations(self.reference):
            self.assertIs(self.compare(roster=group), group in accepted)

    def test_red_florges_fairy_base_psychic_tera_and_exact_levels(self):
        a, b, c, f = self.reference
        for invalid in ((replace(a, level=44.0), b, c, f),
                        (a, b, replace(c, level=45), f),
                        (a, b, c, replace(f, form="BLUE_FLOWER")),
                        (a, b, c, replace(f, native_types=("PSYCHIC",))),
                        (a, b, c, replace(f, observed_tera="FAIRY"))):
            self.assertFalse(self.compare(roster=invalid))

    def test_emily_rafael_and_rematch_are_not_the_first_tulip_fight(self):
        for battle in ("emily_trial", "rafael_trial", "tulip_rematch", "tulip_defeated"):
            self.assertFalse(self.compare(battle=battle))


if __name__ == "__main__":
    unittest.main(verbosity=2)
