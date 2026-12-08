from itertools import permutations
import unittest

import paldea_l05_lighthouse_arven_closure as qa

FIVE = ("STONY_CLIFF", "OPEN_SKY", "LURKING_STEEL", "QUAKING_EARTH", "FALSE_DRAGON")


class LighthouseArvenClosure(unittest.TestCase):
    def check(self, trace=qa.CLEAR, titans=FIVE, edition="VIOLET"):
        return qa.compare(edition=edition, completed_titans=titans, trace=trace)

    def test_five_climb_recovery_lab_request_challenge_win_clear_are_distinct(self):
        expected = (qa.Decision.TITANS_ONLY, qa.Decision.CLIMB_ONLY,
                    qa.Decision.RECOVERY_OBSERVED, qa.Decision.LIGHTHOUSE_LAB_VISIT,
                    qa.Decision.AREA_ZERO_REQUEST_ONLY, qa.Decision.ARVEN_CHALLENGE_ONLY,
                    qa.Decision.ARVEN_VICTORY_ONLY, qa.Decision.ROUTE_CLEAR_MARKER)
        for trace, result in zip(((), qa.CLIMB, qa.RECOVERY, qa.LAB, qa.REQUEST, qa.CHALLENGE,
                                 qa.VICTORY, qa.CLEAR), expected):
            self.assertIs(self.check(trace), result)

    def test_titans_are_a_set_not_a_story_order_rule(self):
        for inventory in permutations(FIVE):
            self.assertIs(self.check(titans=inventory), qa.Decision.ROUTE_CLEAR_MARKER)

    def test_climb_cannot_replace_missing_or_duplicate_titan(self):
        four = FIVE[1:]
        for incomplete in (four, (*four, "FALSE_DRAGON"), (*four, "GYM_BADGE")):
            self.assertIs(self.check(qa.CLIMB, incomplete), qa.Decision.UNVERIFIED)
            self.assertIs(self.check(titans=incomplete), qa.Decision.UNVERIFIED)

    def test_no_route_clear_from_invitation_or_win_without_followup_marker(self):
        for trace in ((*qa.REQUEST, qa.CLEAR[-1]), (*qa.VICTORY, qa.CLEAR[-1]),
                      (*qa.REQUEST, "zero_gate_open"), (*qa.CLEAR, "area_zero_unlocked")):
            self.assertIs(self.check(trace), qa.Decision.UNVERIFIED)

    def test_lighthouse_call_and_remote_request_are_not_same_scene(self):
        for missing in (3, 4, 5, 6):
            self.assertIs(self.check(qa.CLEAR[:missing] + qa.CLEAR[missing+1:]),
                          qa.Decision.UNVERIFIED)

    def test_not_scarlet_rematch_real_heal_or_save_contract(self):
        self.assertIs(self.check(edition="SCARLET"), qa.Decision.UNVERIFIED)
        for extra in ("arven_rematch", "automatic_party_heal", "native_laboratory_open", "mandatory_save"):
            self.assertIs(self.check((*qa.CLEAR, extra)), qa.Decision.UNVERIFIED)
