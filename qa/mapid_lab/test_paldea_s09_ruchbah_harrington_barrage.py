import unittest
import paldea_s09_ruchbah_harrington_barrage as r


class RuchbahFirstBarrage(unittest.TestCase):
    def compare(self, **changes):
        log = dict(edition="VIOLET", squad="RUCHBAH", gate_opponent="HARRINGTON",
                   gate_roster=(("MORGREM", 48), ("HATTREM", 49)),
                   trace=r.START, slots=(1, 2, 3), rules=(30, 600),
                   mode="LETS_GO", result=r.Clear(30, True, True))
        log.update(changes)
        return r.compare(**log)

    def test_gate_win_and_briefing_are_not_barrage(self):
        for trace, expected in ((r.GATE, r.Decision.GATE_WIN), (r.BRIEFING, r.Decision.BRIEFED)):
            self.assertIs(self.compare(trace=trace, slots=(), rules=None, mode=None, result=None),
                          expected)
            self.assertIs(self.compare(trace=trace), r.Decision.UNVERIFIED)

    def test_do_not_confuse_tutor_with_grunt_other_director_or_boss(self):
        for opponent in ("RUCHBAH_GRUNT", "CLIVE", "CLAVELL", "YOUSSEF", "ORTEGA"):
            self.assertIs(self.compare(gate_opponent=opponent), r.Decision.UNVERIFIED)

    def test_exact_observed_gate_roster(self):
        for roster in (r.ROSTER[::-1], (("GRIMMSNARL", 48), r.ROSTER[1]),
                       (r.ROSTER[0], ("HATTERENE", 49)),
                       (r.ROSTER[0], ("HATTREM", 50))):
            self.assertIs(self.compare(gate_roster=roster), r.Decision.UNVERIFIED)

    def test_post_win_explanation_and_gate_confirmation_cannot_be_skipped(self):
        for i in range(2, 6):
            self.assertIs(self.compare(trace=r.START[:i] + r.START[i+1:]), r.Decision.UNVERIFIED)

    def test_first_three_slots_and_30_in_10(self):
        self.assertIs(self.compare(result=None), r.Decision.BARRAGE_STARTED)
        self.assertIs(self.compare(), r.Decision.BARRAGE_CLEAR)
        for changes in (dict(slots=(2, 3, 4)), dict(mode="TRAINER_BATTLE"),
                        dict(rules=(50, 600)), dict(rules=(30, 601))):
            self.assertIs(self.compare(**changes), r.Decision.UNVERIFIED)

    def test_unknown_endings_other_bases_or_ortega_battle_are_outside_scope(self):
        for result in (r.Clear(29, True, True), r.Clear(30, False, True),
                       r.Clear(30, True, False)):
            self.assertIs(self.compare(result=result), r.Decision.UNVERIFIED)
        self.assertIs(self.compare(squad="NAVI"), r.Decision.UNVERIFIED)
        self.assertIs(self.compare(edition="SCARLET"), r.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=(*r.START, "ortega_defeated")), r.Decision.UNVERIFIED)
