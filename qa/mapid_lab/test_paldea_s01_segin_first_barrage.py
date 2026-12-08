import unittest

import paldea_s01_segin_first_barrage as qa


class SeginFirstBarrage(unittest.TestCase):
    def check(self, *, squad="SEGIN", trace=qa.START, party_slots=(1, 2, 3),
              rules=(30, 600_000), result=None):
        return qa.compare(squad=squad, trace=trace, party_slots=party_slots,
                          announced_rules=rules, result=result)

    def test_gate_win_is_not_barrage_start_or_boss_win(self):
        self.assertIs(self.check(trace=qa.GUARD, party_slots=(), rules=None),
                      qa.Decision.GATE_GUARD_ONLY)
        self.assertIs(self.check(), qa.Decision.BARRAGE_STARTED)
        self.assertIs(self.check(trace=qa.GUARD, result=qa.Result(30, 300_000, True)),
                      qa.Decision.UNVERIFIED)

    def test_no_shortcut_through_guard_instructions_or_bell(self):
        for missing in (2, 3, 4, 5):
            trace = qa.START[:missing] + qa.START[missing+1:]
            self.assertIs(self.check(trace=trace), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(trace=(*qa.START[:2], "gate_grunt_houndour_lv19",
                                        *qa.START[3:])), qa.Decision.UNVERIFIED)

    def test_first_three_party_slots_not_any_three_or_all_six(self):
        for slots in ((4, 5, 6), (1, 1, 2), (1, 3), (1, 2, 3, 4, 5, 6)):
            self.assertIs(self.check(party_slots=slots), qa.Decision.UNVERIFIED)

    def test_twenty_nine_or_missing_clear_observation_not_enough(self):
        clear = qa.Decision.BARRAGE_CLEAR_WITNESSED
        self.assertIs(self.check(result=qa.Result(30, 300_000, True)), clear)
        self.assertIs(self.check(result=qa.Result(29, 300_000, True)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(result=qa.Result(30, 300_000, False)), qa.Decision.UNVERIFIED)

    def test_exact_deadline_not_inferred_and_observed_rules_not_negotiable(self):
        for result in (qa.Result(30, 600_001, True), qa.Result(30, 600_000, True),
                       qa.Result(30, 0, True), qa.Result(31, 305_000, True)):
            self.assertIs(self.check(result=result), qa.Decision.UNVERIFIED)
        for rules in ((30, 601_000), (20, 600_000)):
            self.assertIs(self.check(rules=rules), qa.Decision.UNVERIFIED)

    def test_not_a_different_squad_or_boss_or_reset(self):
        self.assertIs(self.check(squad="SCHEDAR"), qa.Decision.UNVERIFIED)
        for extra in ("boss_victory", "replay_started", "base_access_open"):
            self.assertIs(self.check(trace=(*qa.START, extra)), qa.Decision.UNVERIFIED)
