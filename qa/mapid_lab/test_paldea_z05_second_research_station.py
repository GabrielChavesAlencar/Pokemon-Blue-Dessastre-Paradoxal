import unittest
from test_paldea_z04_first_research_station import arrived
import paldea_z04_first_research_station as first
import paldea_z05_second_research_station as z


def done_first(**changes):
    data = dict(prior=arrived(), trace=first.LOCK, station=1,
                encounter=first.PARTNER, locks_released=1)
    data.update(changes)
    return data


class SecondResearchStation(unittest.TestCase):
    def check(self, edition="VIOLET", **changes):
        lookalike, foe, level, prof, era, book = z.VARIANTS[edition]
        args = dict(edition=edition, trace=z.HANDOFF, encounter=(lookalike, foe, level),
                    partner=("PENNY", "UMBREON"), explanation=(prof, era, "ZERO_LAB_TIME_MACHINE"),
                    book=("ARVEN", book), prior=done_first() if edition == "VIOLET" else None)
        args.update(changes)
        return z.compare(**args)

    def test_both_edition_traces_finish_with_distinct_handoffs(self):
        for edition in ("SCARLET", "VIOLET"):
            with self.subTest(edition=edition):
                self.assertIs(self.check(edition), z.Decision.EDITION_BOOK_HANDOFF)

    def test_distinct_first_panel_receipts_not_cross_edition_inference(self):
        self.assertIs(self.check(prior=None), z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=done_first(trace=first.ENCOUNTER, locks_released=None)),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.check("SCARLET", prior=done_first()), z.Decision.UNVERIFIED)
        self.assertIs(self.check("SCARLET", trace=z.HANDOFF[1:]), z.Decision.UNVERIFIED)

    def test_lookalike_is_not_battle_species_and_partner_is_penny(self):
        self.assertIs(self.check(trace=z.ENCOUNTER, explanation=None, book=None),
                      z.Decision.STATION_2_ENCOUNTER)
        for wrong in (("DELIBIRD", "DELIBIRD", 62), ("JIGGLYPUFF", "SCREAM_TAIL", 62),
                      ("DELIBIRD", "IRON_BUNDLE", 64)):
            self.assertIs(self.check(encounter=wrong), z.Decision.UNVERIFIED)
        self.assertIs(self.check(partner=("NEMONA", "LYCANROC")), z.Decision.UNVERIFIED)

    def test_professor_and_origin_match_the_observed_edition(self):
        for wrong in (("SADA", "ANCIENT", "ZERO_LAB_TIME_MACHINE"),
                      ("TURO", "ANCIENT", "ZERO_LAB_TIME_MACHINE"),
                      ("TURO", "FUTURE", "STATION_2_TIME_MACHINE")):
            self.assertIs(self.check(explanation=wrong), z.Decision.UNVERIFIED)

    def test_arven_reads_then_gives_book_only_after_second_panel(self):
        self.assertIs(self.check(trace=z.LOCK, book=None), z.Decision.STATION_2_LOCK)
        for trace in (z.LOCK, (*z.LOCK[:-2], z.HANDOFF[-1]), (*z.LOCK[:-3], *z.HANDOFF[-3:])):
            self.assertIs(self.check(trace=trace), z.Decision.UNVERIFIED)
        for wrong in (("TURO", "VIOLET_BOOK"), ("ARVEN", "SCARLET_BOOK")):
            self.assertIs(self.check(book=wrong), z.Decision.UNVERIFIED)

    def test_no_credit_for_third_station_lab_or_repeat_book(self):
        for extra in ("station_3_reached", "zero_lab_open", z.HANDOFF[-1]):
            self.assertIs(self.check(trace=(*z.HANDOFF, extra)), z.Decision.UNVERIFIED)
