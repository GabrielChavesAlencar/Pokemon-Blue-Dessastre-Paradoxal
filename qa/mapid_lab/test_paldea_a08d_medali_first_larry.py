from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a08c_medali_secret_order as order
import paldea_a08d_medali_first_larry as gate
from test_paldea_a08c_medali_secret_order import SIGNATURE


class LarryEntry(unittest.TestCase):
    def setUp(self):
        self.beats = (
            gate.Beat("medali:treasure_eatery", "battle_court_revealed"),
            gate.Beat("medali:treasure_eatery_counter", "talk_to_attendant_again"),
            gate.Beat("medali:treasure_eatery_court", "larry_introduction"),
            gate.Beat("medali:first_larry_gym_battle", "battle_begins"),
        )
        self.roster = (
            gate.Opponent("KOMALA", 35, ("NORMAL",)),
            gate.Opponent("DUDUNSPARCE", 35, ("NORMAL",), form="TWO_SEGMENT"),
            gate.Opponent("STARAPTOR", 36, ("NORMAL", "FLYING"), observed_tera="NORMAL"),
        )

    def compare(self, *, phase=order.Phase.TEST_OPEN, submit=order.Mode.SECRET_ORDER,
                choices=SIGNATURE, followup=order.Mode.FOLLOWUP, beats=None, roster=None,
                battle="first_medali_gym_battle"):
        return gate.compares_entry(
            phase, submit, choices, followup, self.beats if beats is None else beats,
            self.roster if roster is None else roster, battle=battle,
        )

    def test_correct_order_then_distinct_eatery_counter_interaction(self):
        self.assertTrue(self.compare())

    def test_wrong_order_unregistered_and_replay_are_not_entry_evidence(self):
        self.assertFalse(self.compare(choices=(*SIGNATURE[:3], "nothing")))
        self.assertFalse(self.compare(choices=None))
        self.assertFalse(self.compare(phase=order.Phase.NOT_ENROLLED))
        self.assertFalse(self.compare(phase=order.Phase.TEST_PASSED))

    def test_dining_and_tera_do_not_submit_or_follow_up(self):
        for mode in (order.Mode.DINING, order.Mode.TERA_SERVICE):
            self.assertFalse(self.compare(submit=mode))
            self.assertFalse(self.compare(followup=mode))

    def test_reject_immediate_battle_or_second_gym_building_assumption(self):
        reveal, counter, intro, fight = self.beats
        for beats in ((reveal, intro, fight), (counter, reveal, intro, fight),
                      (reveal, counter, counter, intro, fight),
                      (reveal, replace(counter, scene="medali:gym_building"), intro, fight)):
            self.assertFalse(self.compare(beats=beats))

    def test_roster_order_levels_and_dudunsparce_two_segments(self):
        for candidate in permutations(self.roster):
            self.assertIs(self.compare(roster=candidate), candidate == self.roster)
        k, d, s = self.roster
        self.assertFalse(self.compare(roster=(replace(k, level=35.0), d, s)))
        self.assertFalse(self.compare(roster=(k, replace(d, form="THREE_SEGMENT"), s)))
        self.assertFalse(self.compare(roster=(k, d, replace(s, observed_tera="FLYING"))))

    def test_elite_four_rematch_and_eatery_prize_not_entry(self):
        for battle in ("larry_elite_four", "larry_postgame_rematch", "larry_gym_victory"):
            self.assertFalse(self.compare(battle=battle))


if __name__ == "__main__":
    unittest.main(verbosity=2)
