import unittest
import paldea_s07_navi_youssef_first_barrage as navi


class NaviFirstBarrage(unittest.TestCase):
    def compare(self, **changes):
        case = dict(edition="VIOLET", squad="NAVI",
                    gate_opponent=("YOUSSEF", "ACADEMY_STUDENT_NON_MEMBER"),
                    trace=navi.START, slots=(1, 2, 3), rules=(30, 600),
                    mode="LETS_GO_AUTO_BATTLE", result=navi.Clear(30, True, True))
        case.update(changes)
        return navi.compare(**case)

    def test_gate_win_and_briefing_do_not_start_barrage(self):
        for trace, state in ((navi.GATE, navi.Decision.GATE_WIN),
                             (navi.BRIEFING, navi.Decision.BRIEFED)):
            with self.subTest(trace=trace):
                self.assertIs(self.compare(trace=trace, slots=(), rules=None, mode=None,
                                           result=None), state)
                self.assertIs(self.compare(trace=trace), navi.Decision.UNVERIFIED)

    def test_opponent_is_youssef_not_grunt_atticus_or_team_member(self):
        for actor in (("NAVI_GRUNT", "TEAM_STAR"), ("YOUSSEF", "TEAM_STAR"),
                      ("ATTICUS", "BOSS"), ("CLIVE", "ACADEMY_STUDENT_NON_MEMBER")):
            with self.subTest(actor=actor):
                self.assertIs(self.compare(gate_opponent=actor), navi.Decision.UNVERIFIED)

    def test_no_skipping_youssef_win_clive_briefing_or_gate_confirmation(self):
        for i in range(len(navi.START)-1):
            with self.subTest(i=i):
                self.assertIs(self.compare(trace=navi.START[:i] + navi.START[i+1:]),
                              navi.Decision.UNVERIFIED)

    def test_three_first_slots_lets_go_30_in_10(self):
        self.assertIs(self.compare(result=None), navi.Decision.BARRAGE_STARTED)
        self.assertIs(self.compare(), navi.Decision.BARRAGE_CLEAR)
        for changes in (dict(slots=(2, 3, 4)), dict(mode="TRAINER_BATTLE"),
                        dict(rules=(50, 600)), dict(rules=(30, 599))):
            self.assertIs(self.compare(**changes), navi.Decision.UNVERIFIED)

    def test_no_premature_boundary_or_boss_outcome_claim(self):
        for clear in (navi.Clear(29, True, True), navi.Clear(30, False, True),
                      navi.Clear(30, True, False)):
            self.assertIs(self.compare(result=clear), navi.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=(*navi.START, "atticus_defeated")),
                      navi.Decision.UNVERIFIED)

    def test_neither_other_base_nor_unattested_edition(self):
        self.assertIs(self.compare(squad="SCHEDAR"), navi.Decision.UNVERIFIED)
        self.assertIs(self.compare(edition="SCARLET"), navi.Decision.UNVERIFIED)
