from dataclasses import replace
from itertools import permutations
import unittest

import paldea_a14e_league_hassel_handoff as hassel
import paldea_a14f_league_geeta_handoff as qa
from test_paldea_a14e_league_hassel_handoff import LARRY, HANDOFF as HASSEL_HANDOFF

HASSEL = dict(first_larry=LARRY, handoff=HASSEL_HANDOFF, roster=hassel.BLACKJACK_TRACE)
HANDOFF = (*qa.ROOFTOP, *qa.INTRO)


class FirstGeeta(unittest.TestCase):
    def check(self, handoff=HANDOFF, roster=qa.YUKISIRO_TRACE, first_hassel=HASSEL):
        return qa.compare(first_hassel=first_hassel, handoff=handoff, roster=roster)

    def test_witnessed_orders_and_different_unverified_middle_sequences(self):
        for middle in permutations(qa.YUKISIRO_TRACE[1:5]):
            roster = (qa.ESPATHRA, *middle, qa.GLIMMORA)
            result = (qa.Decision.FIRST_CHAMPION_BATTLE_WITNESSED if roster in qa.WITNESSED_TRACES
                      else qa.Decision.TEAM_ORDER_UNVERIFIED)
            self.assertIs(self.check(roster=roster), result)
        self.assertEqual(len(set(qa.WITNESSED_TRACES)), 3)

    def test_rooftop_arrival_does_not_count_as_battle(self):
        self.assertIs(self.check(qa.ROOFTOP, ()), qa.Decision.ROOFTOP_ONLY)
        self.assertIs(self.check(qa.ROOFTOP), qa.Decision.UNVERIFIED)

    def test_hassel_victory_then_explicit_pass_is_required(self):
        for events in (HANDOFF[1:], ("first_elite_hassel_lost", *HANDOFF[1:]),
                       (HANDOFF[0], *HANDOFF[2:]), (HANDOFF[0], HANDOFF[2], HANDOFF[1], *HANDOFF[3:])):
            self.assertIs(self.check(events), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(first_hassel={**HASSEL, "handoff": ()}), qa.Decision.UNVERIFIED)

    def test_elite_room_club_rematch_and_dlc_are_not_rooftop_first_challenge(self):
        for arena in ("same_elite_room", "blueberry_league_club", "academy_tournament"):
            self.assertIs(self.check((*HANDOFF[:3], arena, *qa.INTRO)), qa.Decision.UNVERIFIED)
        rematch_order = (qa.GLIMMORA, qa.ESPATHRA, qa.GOGOAT, qa.VELUZA, qa.AVALUGG, qa.KINGAMBIT)
        self.assertIs(self.check(roster=rematch_order), qa.Decision.UNVERIFIED)

    def test_level_form_types_and_tera_matter(self):
        for i, fields in ((0, {"level": 69}), (1, {"types": frozenset(("DARK",))}),
                          (3, {"form": "HISUI"}), (5, {"tera": "POISON"})):
            roster = list(qa.YUKISIRO_TRACE)
            roster[i] = replace(roster[i], **fields)
            self.assertIs(self.check(roster=tuple(roster)), qa.Decision.UNVERIFIED)

    def test_no_healing_condition_exact_motion_input_or_victory_rewards(self):
        for extra in ("required_heal", "first_free_step", "specific_button", "geeta_victory",
                      "champion_reward"):
            self.assertIs(self.check((*HANDOFF, extra)), qa.Decision.UNVERIFIED)
