from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a14b_first_rika_battle as rika
import paldea_a14c_league_poppy_handoff as qa
from test_paldea_a14a_league_assessment import BADGES, END, MOCK, REFUSAL, START, VIOLET

RIKA = dict(assessment=("VIOLET", BADGES, "SPRIGATITO", START, VIOLET, END),
            handoff=rika.HANDOFF, roster=rika.MARUMEL_TRACE)
HANDOFF = (*qa.ARRIVAL, *qa.WITH_PREPARATION)


class PoppyHandoff(unittest.TestCase):
    def check(self, handoff=HANDOFF, roster=qa.WITNESSED_ROSTER, first_rika=RIKA):
        return qa.compare(first_rika=first_rika, handoff=handoff, roster=roster)

    def test_arrival_does_not_trigger_or_count_battle(self):
        self.assertIs(self.check(qa.ARRIVAL, ()), qa.Decision.ARRIVAL_ONLY)
        self.assertIs(self.check(qa.ARRIVAL), qa.Decision.UNVERIFIED)

    def test_first_battle_with_witnessed_prep_and_no_claim_of_required_item(self):
        self.assertIs(self.check(), qa.Decision.FIRST_BATTLE_WITNESSED)
        self.assertIs(self.check((*qa.ARRIVAL, *qa.INTRO)), qa.Decision.FIRST_BATTLE_WITNESSED)

    def test_first_win_required_by_comparator_and_wrong_order_rejected(self):
        for handoff in (HANDOFF[1:], ("first_elite_rika_lost", *HANDOFF[1:]),
                        (*qa.ARRIVAL[::-1], *qa.INTRO),
                        (*qa.ARRIVAL, qa.INTRO[1]), (*HANDOFF, "poppy_victory")):
            self.assertIs(self.check(handoff), qa.Decision.UNVERIFIED)

    def test_refused_mock_and_incomplete_rika_evidence_never_join(self):
        mock = ("VIOLET", BADGES - {"ALFORNADA", "GLASEADO"}, "QUAXLY", START, MOCK, REFUSAL)
        for evidence in ({**RIKA, "assessment": mock}, {**RIKA, "handoff": ()}):
            self.assertIs(self.check(first_rika=evidence), qa.Decision.UNVERIFIED)

    def test_separate_roster_identity_from_unverified_middle_order(self):
        for middle in permutations(qa.WITNESSED_ROSTER[1:4]):
            roster = (qa.COPPERAJAH, *middle, qa.TINKATON)
            decision = (qa.Decision.FIRST_BATTLE_WITNESSED if roster == qa.WITNESSED_ROSTER
                        else qa.Decision.TEAM_ORDER_UNVERIFIED)
            self.assertIs(self.check(roster=roster), decision)

    def test_bad_level_type_tera_duplicate_and_swapped_bookends_rejected(self):
        for i, fields in ((0, {"level": 57}), (3, {"types": frozenset(("STEEL",))}),
                          (4, {"tera": "FAIRY"}), (3, {"species": "CORVIKNIGHT"})):
            roster = list(qa.WITNESSED_ROSTER)
            roster[i] = qa.CORVIKNIGHT if "species" in fields else replace(roster[i], **fields)
            self.assertIs(self.check(roster=tuple(roster)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(roster=qa.WITNESSED_ROSTER[::-1]), qa.Decision.UNVERIFIED)
