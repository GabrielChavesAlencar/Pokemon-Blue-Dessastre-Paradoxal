from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a11c_kofu_tutorial as tutorial
import paldea_a11d_cascarrafa_first_kofu as proof
from test_paldea_a11c_kofu_tutorial import CANONICAL


class KofuEntry(unittest.TestCase):
    def setUp(self):
        self.beats = (
            proof.Beat("cascarrafa:gym_court", "kofu_introduction"),
            proof.Beat("cascarrafa:first_kofu_gym_battle", "start"),
        )
        self.roster = (
            proof.Opponent("VELUZA", 29, ("WATER", "PSYCHIC")),
            proof.Opponent("WUGTRIO", 29, ("WATER",)),
            proof.Opponent("CRABOMINABLE", 30, ("FIGHTING", "ICE"), "WATER"),
        )

    def compare(self, *, receipts=CANONICAL, beats=None, roster=None,
                battle="first_cascarrafa_gym_battle"):
        return proof.compares_entry(
            receipts, self.beats if beats is None else beats,
            self.roster if roster is None else roster, battle=battle,
        )

    def test_accepts_complete_path_before_first_gym_battle(self):
        self.assertTrue(self.compare())

    def test_market_success_alone_does_not_start_the_gym_battle(self):
        for count in range(len(CANONICAL)):
            self.assertFalse(self.compare(receipts=CANONICAL[:count]))

    def test_cannot_use_ordinary_market_evidence_or_repeat_a_receipt(self):
        wrong = replace(CANONICAL[4], source=tutorial.Source.ORDINARY_MARKET)
        self.assertFalse(self.compare(receipts=(*CANONICAL[:4], wrong, *CANONICAL[5:])))
        self.assertFalse(self.compare(receipts=(*CANONICAL, CANONICAL[-1])))
        self.assertFalse(self.compare(receipts=(*CANONICAL[:2], CANONICAL[1], *CANONICAL[2:])))

    def test_requires_intro_at_gym_court_before_first_battle(self):
        intro, start = self.beats
        for seq in ((start, intro), (intro,), (intro, intro, start),
                    (replace(intro, scene="porto_marinada:auction"), start)):
            self.assertFalse(self.compare(beats=seq))
        for other in ("hugo_trial", "postgame_rematch", "gym_victory"):
            self.assertFalse(self.compare(battle=other))

    def test_exact_observed_roster_and_order(self):
        for choice in permutations(self.roster):
            self.assertIs(self.compare(roster=choice), choice == self.roster)
        self.assertFalse(self.compare(roster=self.roster[:2]))

    def test_native_typing_and_ace_tera_are_distinct(self):
        v, w, c = self.roster
        for wrong in ((replace(v, level=29.0), w, c),
                      (v, replace(w, level=30), c),
                      (v, w, replace(c, native_types=("WATER",))),
                      (v, w, replace(c, observed_tera="ICE"))):
            self.assertFalse(self.compare(roster=wrong))


if __name__ == "__main__":
    unittest.main(verbosity=2)
