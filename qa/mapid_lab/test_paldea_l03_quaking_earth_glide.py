from dataclasses import replace
import unittest

import paldea_l03_quaking_earth_glide as qa

GREAT_TUSK = (
    qa.Beat("asado_first_solo_battle", "GREAT_TUSK"),
    qa.Beat("arven_joins_separate_battle", "SCOVILLAIN"),
    qa.Beat("asado_second_partner_battle", "GREAT_TUSK"),
    qa.Beat("second_battle_won", "GREAT_TUSK"),
    qa.Beat("sour_herba_mystica_found", "ARVEN"),
    qa.Beat("arven_sandwich_prepared", "SOUR_HERBA_MYSTICA"),
    qa.Beat("sandwich_shared", "KORAIDON"), qa.Beat("glide_notice", "KORAIDON"),
)
IRON_TREADS = tuple(replace(b, subject={"GREAT_TUSK": "IRON_TREADS", "KORAIDON": "MIRAIDON"}
                           .get(b.subject, b.subject)) for b in GREAT_TUSK)


class QuakingEarth(unittest.TestCase):
    def check(self, trace, edition="SCARLET"):
        return qa.compare(edition=edition, trace=trace)

    def test_both_editions_and_distinct_stages(self):
        stages = ((1, qa.Decision.SOLO_BATTLE_ONLY), (3, qa.Decision.PARTNER_BATTLE_ONLY),
                  (4, qa.Decision.SECOND_WIN_ONLY), (6, qa.Decision.SOUR_CAMP_ONLY),
                  (8, qa.Decision.GLIDE_NOTICE))
        for edition, trace in (("SCARLET", GREAT_TUSK), ("VIOLET", IRON_TREADS)):
            for length, decision in stages:
                self.assertIs(self.check(trace[:length], edition), decision)

    def test_edition_cannot_use_other_titan_even_in_first_battle(self):
        for length in (1, 8):
            self.assertIs(self.check(GREAT_TUSK[:length], "VIOLET"), qa.Decision.UNVERIFIED)
            self.assertIs(self.check(IRON_TREADS[:length]), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(GREAT_TUSK), qa.Decision.GLIDE_NOTICE)

    def test_first_and_partner_battles_are_separate_and_same_species(self):
        for trace in (GREAT_TUSK[1:], (GREAT_TUSK[0], *IRON_TREADS[1:3]),
                      (GREAT_TUSK[0], replace(GREAT_TUSK[1], subject="SHELLDER"), *GREAT_TUSK[2:]),
                      (qa.Beat("area_zero_great_tusk_encounter", "GREAT_TUSK"),)):
            self.assertIs(self.check(trace), qa.Decision.UNVERIFIED)

    def test_win_does_not_prove_campless_or_early_glide(self):
        for trace in ((*GREAT_TUSK[:4], GREAT_TUSK[-1]), GREAT_TUSK[:-1],
                      (*GREAT_TUSK[:-2], GREAT_TUSK[-1], GREAT_TUSK[-2])):
            self.assertIs(self.check(trace), qa.Decision.UNVERIFIED)

    def test_wrong_herb_rider_or_ability_is_unverified(self):
        for index, subject in ((5, "SWEET_HERBA_MYSTICA"), (6, "MIRAIDON"), (7, "MIRAIDON")):
            trace = list(GREAT_TUSK)
            trace[index] = replace(trace[index], subject=subject)
            self.assertIs(self.check(tuple(trace)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check((*GREAT_TUSK[:-1], qa.Beat("flight_notice", "KORAIDON"))),
                      qa.Decision.UNVERIFIED)

    def test_no_capture_hp_order_or_geometry_claims(self):
        for label in ("capture", "hp_threshold", "requires_previous_titan", "arena_coordinates"):
            self.assertIs(self.check((*GREAT_TUSK, qa.Beat(label, "GREAT_TUSK"))),
                          qa.Decision.UNVERIFIED)
