import unittest

import paldea_l04_false_dragon_climb as qa


class FalseDragon(unittest.TestCase):
    def check(self, trace, edition="VIOLET", fed_rider=None):
        return qa.compare(edition=edition, trace=trace, fed_rider=fed_rider)

    def test_call_then_two_dondozo_encounters_and_one_tatsugiri_encounter(self):
        for trace, result in ((qa.CALL, qa.Decision.CALL_ONLY),
                              (qa.SOLO, qa.Decision.DONDOZO_SOLO_ONLY),
                              (qa.PAIR, qa.Decision.DONDOZO_PARTNER_WIN_ONLY),
                              (qa.THIRD, qa.Decision.TITAN_TATSUGIRI_WIN_ONLY)):
            self.assertIs(self.check(trace), result)

    def test_generic_tatsugiri_or_direct_dondozo_is_not_observed_call(self):
        for trace in (("ordinary_tatsugiri_seen", *qa.SOLO[1:]), qa.SOLO[2:],
                      (*qa.CALL, "tatsugiri_first_solo_fight")):
            self.assertIs(self.check(trace), qa.Decision.UNVERIFIED)

    def test_cannot_substitute_second_dondozo_win_for_tatsugiri_victory(self):
        for trace in ((*qa.PAIR, *qa.CAMP[-2:]), (*qa.SOLO, *qa.THIRD[-2:]),
                      (*qa.PAIR, "titan_tatsugiri_next_battle", "titan_tatsugiri_lost")):
            self.assertIs(self.check(trace), qa.Decision.UNVERIFIED)

    def test_camp_notice_and_sandwich_are_separate(self):
        self.assertIs(self.check(qa.CAMP), qa.Decision.CAMP_ONLY)
        for trace in ((*qa.THIRD, *qa.CLIMB[-2:]), (*qa.CAMP, "climb_notice"), qa.CLIMB[:-1]):
            self.assertIs(self.check(trace, fed_rider="MIRAIDON"), qa.Decision.UNVERIFIED)

    def test_climb_notice_is_bound_to_each_editions_ride_partner(self):
        for edition, rider in qa.RIDERS.items():
            self.assertIs(self.check(qa.CLIMB, edition, rider), qa.Decision.CLIMB_NOTICE)
        self.assertIs(self.check(qa.CLIMB, "SCARLET", "MIRAIDON"), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(qa.CLIMB), qa.Decision.UNVERIFIED)

    def test_no_unobserved_repeat_water_gate_level_or_map_proof(self):
        for label in ("swim_gate", "previous_four_titans_required", "capture", "hp_threshold",
                      "island_coordinates", "automatic_full_heal", "climb_notice"):
            self.assertIs(self.check((*qa.CLIMB, label), fed_rider="MIRAIDON"),
                          qa.Decision.UNVERIFIED)
