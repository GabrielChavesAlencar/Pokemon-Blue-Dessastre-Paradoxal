import unittest
from test_paldea_z06_third_research_station import handed
import paldea_z06_third_research_station as third
import paldea_z07_fourth_research_station as z


def first_three(edition, **changes):
    foe, expl = third.VARIANTS[edition]
    data = dict(prior=handed(edition), edition=edition, trace=third.LOCK,
                opponent=foe, partner=third.PARTNER, explanation=expl, lock_stations=(1, 2, 3))
    data.update(changes)
    return data


class FourthResearchStation(unittest.TestCase):
    def check(self, edition="VIOLET", **changes):
        data = dict(prior=first_three(edition), edition=edition, trace=z.PANEL,
                    caller=z.PROFESSOR[edition], released=(1, 2, 3, 4))
        data.update(changes)
        return z.compare(**data)

    def test_fourth_panel_after_prior_three_in_both_editions(self):
        for edition in ("SCARLET", "VIOLET"):
            self.assertIs(self.check(edition), z.Decision.FOURTH_PANEL_ALL_LOCKS_RELEASED)

    def test_third_battle_or_explanation_alone_are_not_third_panel(self):
        self.assertIs(self.check(prior=first_three("VIOLET", trace=third.EXPLANATION,
                                                  lock_stations=None)), z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=first_three("SCARLET")), z.Decision.UNVERIFIED)

    def test_no_scripted_exterior_battle_in_the_witnessed_trace(self):
        self.assertIs(self.check(trace=z.INTERIOR, caller=None, released=None),
                      z.Decision.FOURTH_STATION_INTERIOR)
        wrong = (*z.INTERIOR[:3], "station_4_scripted_battle", *z.INTERIOR[3:])
        self.assertIs(self.check(trace=wrong, caller=None, released=None),
                      z.Decision.UNVERIFIED)

    def test_edition_specific_interruption_before_panel(self):
        self.assertIs(self.check(trace=z.CALL, released=None), z.Decision.INTERRUPTED_CALL)
        self.assertIs(self.check(trace=z.CALL), z.Decision.UNVERIFIED)
        self.assertIs(self.check(caller="SADA"), z.Decision.UNVERIFIED)
        self.assertIs(self.check(trace=(*z.INTERIOR, *z.PANEL[-2:])), z.Decision.UNVERIFIED)

    def test_all_four_distinct_lock_receipts_and_panel_order(self):
        for value in ((1, 2, 3), (1, 2, 3, 3), (1, 2, 3, 5), None):
            self.assertIs(self.check(released=value), z.Decision.UNVERIFIED)
        self.assertIs(self.check(trace=(*z.CALL, *z.PANEL[-2:][::-1])),
                      z.Decision.UNVERIFIED)

    def test_not_lab_arrival_opening_or_panel_repeat(self):
        for extra in ("reach_zero_lab_door", "open_zero_lab_door", "enter_zero_lab",
                      "use_station_4_panel"):
            self.assertIs(self.check(trace=(*z.PANEL, extra)), z.Decision.UNVERIFIED)
