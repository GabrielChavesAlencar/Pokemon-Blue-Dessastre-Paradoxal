"""Independent audit for the edition book -> first AI battle boundary."""
import unittest

from paldea_a13ap_zero_lab_pedestal import Beat, Book, Comparison, Edition, Note, Opponent, Site, compare


class PedestalBoundaryTest(unittest.TestCase):
    # Independent evidence fixtures: do not import the implementation's expected().
    FIXTURES = {
        Edition.SCARLET: (
            Note(Beat.PEDESTAL), Note(Beat.INSERTION, Book.SCARLET, True),
            Note(Beat.OVERRIDE), Note(Beat.FIRST_AI, Opponent.SADA),
        ),
        Edition.VIOLET: (
            Note(Beat.PEDESTAL), Note(Beat.INSERTION, Book.VIOLET, True),
            Note(Beat.OVERRIDE), Note(Beat.FIRST_AI, Opponent.TURO),
        ),
    }

    def audit(self, edition, notes, site=Site.STORY_PEDESTAL):
        return compare(edition, site, notes)

    def test_version_book_and_first_ai(self):
        for edition, fixture in self.FIXTURES.items():
            with self.subTest(edition=edition):
                self.assertEqual(self.audit(edition, fixture), Comparison(4, True))

    def test_wrong_book_opponent_or_edition_refused(self):
        s = self.FIXTURES[Edition.SCARLET]
        v = self.FIXTURES[Edition.VIOLET]
        self.assertEqual(self.audit(Edition.VIOLET, s), Comparison(1, False))
        self.assertEqual(self.audit(Edition.SCARLET, v), Comparison(1, False))
        self.assertEqual(self.audit(Edition.SCARLET, s[:3] + v[3:]), Comparison(3, False))
        self.assertEqual(self.audit("scarlet", s), Comparison())

    def test_confirmation_is_explicit_and_not_an_inventory_assumption(self):
        for edition, fixture in self.FIXTURES.items():
            for payload, answer in ((fixture[1].reported, None), (fixture[1].reported, False),
                                    (fixture[1].reported, 1), (None, True)):
                trace = fixture[:1] + (Note(Beat.INSERTION, payload, answer),) + fixture[2:]
                self.assertEqual(self.audit(edition, trace), Comparison(1, False))

    def test_pedestal_first_and_override_before_fight(self):
        s = self.FIXTURES[Edition.SCARLET]
        for trace in (s[1:], s[:1] + s[2:], s[:2] + s[-1:] + s[2:3]):
            self.assertFalse(self.audit(Edition.SCARLET, trace).exact_sequence_observed)
        for i in range(4):
            self.assertEqual(self.audit(Edition.SCARLET, s[:i]), Comparison(i, False))

    def test_lower_pedestal_is_not_workroom_dlc_or_portal(self):
        v = self.FIXTURES[Edition.VIOLET]
        for site in (Site.UNDERDEPTHS, Site.WORK_ROOM, "base_story_time_machine_pedestal", None):
            self.assertEqual(self.audit(Edition.VIOLET, v, site), Comparison())
        self.assertEqual(self.audit(Edition.VIOLET, list(v)), Comparison())

    def test_repeated_book_and_later_battle_not_first_handoff(self):
        v = self.FIXTURES[Edition.VIOLET]
        later = Note(Beat.FIRST_AI, Opponent.PARADISE_PROTOCOL)
        self.assertEqual(self.audit(Edition.VIOLET, v[:3] + (later,)), Comparison(3, False))
        self.assertEqual(self.audit(Edition.VIOLET, v + (later,)), Comparison(4, False))
        self.assertEqual(self.audit(Edition.VIOLET, v[:2] + v[1:]), Comparison(2, False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
