from dataclasses import replace
import unittest

import paldea_a14b_first_rika_battle as qa
from test_paldea_a14a_league_assessment import BADGES, END, MOCK, REFUSAL, START, VIOLET


class FirstRika(unittest.TestCase):
    def setUp(self):
        self.assessment = ("VIOLET", BADGES, "SPRIGATITO", START, VIOLET, END)

    def check(self, *, assessment=None, handoff=qa.HANDOFF, roster=qa.MARUMEL_TRACE):
        return qa.matches_first_rika(assessment=self.assessment if assessment is None else assessment,
                                     handoff=handoff, roster=roster)

    def test_supported_order_changes_in_the_middle(self):
        self.assertTrue(self.check())
        self.assertTrue(self.check(roster=qa.YUKISIRO_TRACE))
        self.assertNotEqual(qa.MARUMEL_TRACE[1:4], qa.YUKISIRO_TRACE[1:4])

    def test_scarlet_pass_may_be_joined_to_witnessed_scarlet_trace(self):
        responses = list(VIOLET)
        responses[1] = replace(responses[1], value="NARANJA")
        self.assertTrue(self.check(assessment=("SCARLET", BADGES, "SPRIGATITO", START,
                                              tuple(responses), END), roster=qa.YUKISIRO_TRACE))

    def test_six_badge_mock_refusal_cannot_substitute_for_formal_pass(self):
        six = BADGES - {"ALFORNADA", "GLASEADO"}
        self.assertFalse(self.check(assessment=("VIOLET", six, "QUAXLY", START, MOCK, REFUSAL)))

    def test_missing_incomplete_or_reordered_handoff_is_not_a_fight(self):
        for handoff in ((), qa.HANDOFF[:-1], qa.HANDOFF[::-1], qa.HANDOFF[1:],
                        (*qa.HANDOFF, "rika_victory")):
            self.assertFalse(self.check(handoff=handoff))
        self.assertFalse(self.check(assessment=(*self.assessment[:-1], END[:1])))

    def test_wrong_form_level_type_or_tera_rejected(self):
        for i, fields in ((0, {"level": 58}), (1, {"types": frozenset(("GROUND",))}),
                          (3, {"form": "ALOLA"}), (4, {"tera": "POISON"})):
            roster = list(qa.MARUMEL_TRACE)
            roster[i] = replace(roster[i], **fields)
            self.assertFalse(self.check(roster=tuple(roster)))

    def test_other_order_is_unwitnessed_not_claimed_impossible(self):
        self.assertFalse(self.check(roster=(qa.WHISCASH, qa.DUGTRIO, qa.DONPHAN,
                                           qa.CAMERUPT, qa.CLODSIRE)))
        self.assertFalse(self.check(roster=qa.MARUMEL_TRACE[::-1]))
