from copy import deepcopy
from dataclasses import replace
import unittest

import paldea_a14g_geeta_first_recognition as geeta
import paldea_a14h_first_champion_nemona as qa
from test_paldea_a14g_geeta_first_recognition import FIRST_GEETA

RANK = dict(first_geeta=FIRST_GEETA, post_battle=geeta.APPOINTMENT)


def rank_from(starter, category):
    rank = deepcopy(RANK)
    rika = rank["first_geeta"]["first_hassel"]["first_larry"]["first_poppy"]["first_rika"]
    edition, badges, _, start, responses, end = rika["assessment"]
    normalized = list(responses)
    normalized[7] = replace(normalized[7], value=category)
    rika["assessment"] = (edition, badges, starter, start, tuple(normalized), end)
    return rank


class FirstChampionNemona(unittest.TestCase):
    def check(self, rank=None, handoff=qa.BATTLE, roster=qa.DANAMIC_TRACE):
        return qa.compare(rank=rank if rank is not None else rank_from("QUAXLY", "DUCKLING"),
                          handoff=handoff, roster=roster)

    def test_starter_bound_first_observed_aces(self):
        records = (
            ("SPRIGATITO", "GRASS_CAT", (*qa.UNOVIA_TRACE[:-1], qa.QUAQUAVAL),
             qa.Decision.WITNESSED_TEAM_ORDER_UNVERIFIED),
            ("FUECOCO", "FIRE_CROC", qa.UNOVIA_TRACE, qa.Decision.WITNESSED_TEAM_AND_ORDER),
            ("QUAXLY", "DUCKLING", qa.DANAMIC_TRACE, qa.Decision.WITNESSED_TEAM_AND_ORDER),
        )
        for starter, category, roster, result in records:
            self.assertIs(self.check(rank_from(starter, category), roster=roster), result)

    def test_other_starters_roster_fails_even_if_species_set_valid(self):
        self.assertIs(self.check(rank_from("FUECOCO", "FIRE_CROC")), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(roster=qa.UNOVIA_TRACE), qa.Decision.UNVERIFIED)

    def test_same_middle_different_order_stays_unverified(self):
        roster = (qa.LYCANROC, *qa.DANAMIC_TRACE[1:-1][::-1], qa.SKELEDIRGE)
        self.assertIs(self.check(roster=roster), qa.Decision.WITNESSED_TEAM_ORDER_UNVERIFIED)

    def test_only_appointment_opens_plaza_evidence_and_intro_is_not_combat(self):
        unavailable = {**rank_from("QUAXLY", "DUCKLING"), "post_battle": geeta.RECOGNIZED}
        self.assertIs(self.check(unavailable), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(handoff=qa.INTRO, roster=()), qa.Decision.PLAZA_INTRO_ONLY)
        self.assertIs(self.check(handoff=qa.INTRO), qa.Decision.UNVERIFIED)

    def test_no_invented_readiness_button_rematch_or_result(self):
        for handoff in (qa.BATTLE[1:], (*qa.BATTLE, "nemona_defeated"), (*qa.BATTLE, "press_yes"),
                        ("academy_tournament", *qa.BATTLE[1:]), ("league_entrance", *qa.BATTLE[1:])):
            self.assertIs(self.check(handoff=handoff), qa.Decision.UNVERIFIED)

    def test_level_form_types_and_tera_are_checked(self):
        for i, fields in ((0, {"form": "DUSK"}), (2, {"form": "HISUI"}),
                          (3, {"form": "TWO_SEGMENT"}), (4, {"level": 66}), (5, {"tera": "GHOST"})):
            roster = list(qa.DANAMIC_TRACE)
            roster[i] = replace(roster[i], **fields)
            self.assertIs(self.check(roster=tuple(roster)), qa.Decision.UNVERIFIED)
