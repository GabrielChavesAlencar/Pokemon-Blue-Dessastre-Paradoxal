from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a14c_league_poppy_handoff as poppy
import paldea_a14d_league_larry_handoff as qa
from test_paldea_a14c_league_poppy_handoff import RIKA, HANDOFF as POPPY_HANDOFF

POPPY = dict(first_rika=RIKA, handoff=POPPY_HANDOFF, roster=poppy.WITNESSED_ROSTER)
HANDOFF = (*qa.ARRIVAL, *qa.INTRO)


class EliteLarry(unittest.TestCase):
    def check(self, handoff=HANDOFF, roster=qa.BLACKJACK_TRACE, first_poppy=POPPY):
        return qa.compare(first_poppy=first_poppy, handoff=handoff, roster=roster)

    def test_observed_three_middle_orders_and_roster_only_alternatives(self):
        for middle in permutations(qa.BLACKJACK_TRACE[1:4]):
            roster = (qa.TROPIUS, *middle, qa.FLAMIGO)
            result = (qa.Decision.FIRST_BATTLE_WITNESSED if roster in qa.WITNESSED_TRACES
                      else qa.Decision.TEAM_ORDER_UNVERIFIED)
            self.assertIs(self.check(roster=roster), result)
        self.assertEqual(len(set(qa.WITNESSED_TRACES)), 3)

    def test_arrival_not_first_battle(self):
        self.assertIs(self.check(qa.ARRIVAL, ()), qa.Decision.ARRIVAL_ONLY)
        self.assertIs(self.check(qa.ARRIVAL), qa.Decision.UNVERIFIED)

    def test_poppy_must_finish_first_battle_before_handoff(self):
        arrival_only = {**POPPY, "handoff": poppy.ARRIVAL, "roster": ()}
        self.assertIs(self.check(first_poppy=arrival_only), qa.Decision.UNVERIFIED)
        for handoff in (HANDOFF[1:], ("first_elite_poppy_lost", *HANDOFF[1:]),
                        (HANDOFF[0], HANDOFF[2], HANDOFF[1], *qa.INTRO)):
            self.assertIs(self.check(handoff), qa.Decision.UNVERIFIED)

    def test_medali_roster_never_substitutes_for_elite_lineup(self):
        gym = ("KOMALA", "DUDUNSPARCE", "STARAPTOR")
        self.assertIs(self.check(roster=gym), qa.Decision.UNVERIFIED)

    def test_form_level_type_tera_and_bookends_matter(self):
        for i, fields in ((0, {"level": 58}), (1, {"types": frozenset(("NORMAL",))}),
                          (3, {"form": "BAILE"}), (4, {"tera": "FIGHTING"})):
            roster = list(qa.BLACKJACK_TRACE)
            roster[i] = replace(roster[i], **fields)
            self.assertIs(self.check(roster=tuple(roster)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(roster=qa.BLACKJACK_TRACE[::-1]), qa.Decision.UNVERIFIED)

    def test_no_exact_start_input_cure_position_or_larry_victory_in_receipt(self):
        for extra in ("mandatory_interact_button", "automatic_heal", "fixed_position",
                      "larry_victory", "hassel_arrival"):
            self.assertIs(self.check((*HANDOFF, extra)), qa.Decision.UNVERIFIED)
