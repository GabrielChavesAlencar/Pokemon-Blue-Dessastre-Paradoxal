from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a14d_league_larry_handoff as larry
import paldea_a14e_league_hassel_handoff as qa
from test_paldea_a14d_league_larry_handoff import POPPY, HANDOFF as LARRY_HANDOFF

LARRY = dict(first_poppy=POPPY, handoff=LARRY_HANDOFF, roster=larry.BLACKJACK_TRACE)
HANDOFF = (*qa.ARRIVAL, *qa.INTRO)


class FirstHassel(unittest.TestCase):
    def check(self, handoff=HANDOFF, roster=qa.BLACKJACK_TRACE, first_larry=LARRY):
        return qa.compare(first_larry=first_larry, handoff=handoff, roster=roster)

    def test_three_middle_orders_and_unverified_alternatives(self):
        for middle in permutations(qa.BLACKJACK_TRACE[1:4]):
            roster = (qa.NOIVERN, *middle, qa.BAXCALIBUR)
            result = (qa.Decision.FIRST_BATTLE_WITNESSED if roster in qa.WITNESSED_TRACES
                      else qa.Decision.TEAM_ORDER_UNVERIFIED)
            self.assertIs(self.check(roster=roster), result)
        self.assertEqual(len(set(qa.WITNESSED_TRACES)), 3)

    def test_arrival_is_not_battle(self):
        self.assertIs(self.check(qa.ARRIVAL, ()), qa.Decision.ARRIVAL_ONLY)
        self.assertIs(self.check(qa.ARRIVAL), qa.Decision.UNVERIFIED)

    def test_larrys_first_win_precedes_both_calls(self):
        for handoff in (HANDOFF[1:], ("first_elite_larry_lost", *HANDOFF[1:]),
                        (HANDOFF[0], HANDOFF[2], HANDOFF[1], *HANDOFF[3:])):
            self.assertIs(self.check(handoff), qa.Decision.UNVERIFIED)
        before_battle = {**LARRY, "handoff": larry.ARRIVAL, "roster": ()}
        self.assertIs(self.check(first_larry=before_battle), qa.Decision.UNVERIFIED)

    def test_larry_or_rika_alone_does_not_match_observed_two_calls(self):
        for missing in (1, 2):
            self.assertIs(self.check(HANDOFF[:missing] + HANDOFF[missing+1:]),
                          qa.Decision.UNVERIFIED)

    def test_level_type_tera_and_bookends_matter(self):
        for i, fields in ((0, {"level": 61}), (1, {"types": frozenset(("DRAGON",))}),
                          (4, {"tera": "ICE"})):
            roster = list(qa.BLACKJACK_TRACE)
            roster[i] = replace(roster[i], **fields)
            self.assertIs(self.check(roster=tuple(roster)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(roster=qa.BLACKJACK_TRACE[::-1]), qa.Decision.UNVERIFIED)

    def test_no_automatic_start_healing_position_or_finish(self):
        self.assertIs(self.check((*qa.ARRIVAL, qa.INTRO[-1])), qa.Decision.UNVERIFIED)
        for extra in ("automatic_heal", "fixed_position", "hassel_victory", "geeta_arrival"):
            self.assertIs(self.check((*HANDOFF, extra)), qa.Decision.UNVERIFIED)
