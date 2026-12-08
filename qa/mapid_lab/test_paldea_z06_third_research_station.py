import unittest
from test_paldea_z05_second_research_station import done_first
import paldea_z05_second_research_station as second
import paldea_z06_third_research_station as z


def handed(edition, **changes):
    lookalike, foe, level, prof, era, book = second.VARIANTS[edition]
    data = dict(edition=edition, trace=second.HANDOFF, encounter=(lookalike, foe, level),
                partner=("PENNY", "UMBREON"), explanation=(prof, era, "ZERO_LAB_TIME_MACHINE"),
                book=("ARVEN", book), prior=done_first() if edition == "VIOLET" else None)
    data.update(changes)
    return data


class ThirdResearchStation(unittest.TestCase):
    def check(self, edition="VIOLET", **changes):
        opponent, explanation = z.VARIANTS[edition]
        data = dict(prior=handed(edition), edition=edition, trace=z.LOCK, opponent=opponent,
                    partner=z.PARTNER, explanation=explanation, lock_stations=(1, 2, 3))
        data.update(changes)
        return z.compare(**data)

    def test_violet_and_scarlet_end_at_third_panel(self):
        for edition in ("VIOLET", "SCARLET"):
            self.assertIs(self.check(edition), z.Decision.THIRD_LOCK)

    def test_book_handoff_and_matching_edition_required(self):
        self.assertIs(self.check(prior=handed("VIOLET", trace=second.LOCK, book=None)),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=handed("SCARLET")), z.Decision.UNVERIFIED)

    def test_species_level_and_ally_not_titan_fight_or_station_2(self):
        self.assertIs(self.check(trace=z.BATTLE, explanation=None, lock_stations=None),
                      z.Decision.ENCOUNTER)
        for changes in (dict(opponent=("GREAT_TUSK", 62)), dict(opponent=("IRON_TREADS", 64)),
                        dict(opponent=("IRON_BUNDLE", 62)), dict(partner=("ARVEN", "SCOVILLAIN")),
                        dict(partner=("PENNY", "UMBREON"))):
            self.assertIs(self.check(**changes), z.Decision.UNVERIFIED)

    def test_explanation_after_victory_and_inside_not_a_lock_receipt(self):
        self.assertIs(self.check(trace=z.EXPLANATION, lock_stations=None),
                      z.Decision.MOUNT_EXPLAINED)
        for trace in (z.EXPLANATION, (*z.BATTLE, *z.LOCK[5:]), (*z.BATTLE, z.LOCK[3], *z.LOCK[5:])):
            self.assertIs(self.check(trace=trace), z.Decision.UNVERIFIED)
        self.assertIs(self.check(explanation=z.VARIANTS["SCARLET"][1]), z.Decision.UNVERIFIED)

    def test_only_one_new_lock_and_panel_before_receipt(self):
        for ids in ((1, 2), (1, 2, 4), (1, 2, 3, 4), (1, 2, 2), None):
            self.assertIs(self.check(lock_stations=ids), z.Decision.UNVERIFIED)
        self.assertIs(self.check(trace=(*z.EXPLANATION, *z.LOCK[-2:][::-1])),
                      z.Decision.UNVERIFIED)

    def test_no_next_station_open_lab_or_repeat(self):
        for item in ("reach_station_4", "open_zero_lab_door", "use_station_3_panel"):
            self.assertIs(self.check(trace=(*z.LOCK, item)), z.Decision.UNVERIFIED)
