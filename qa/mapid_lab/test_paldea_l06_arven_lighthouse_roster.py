import unittest

import paldea_l06_arven_lighthouse_roster as qa

VIOLET = ("GREEDENT", "CLOYSTER", "SCOVILLAIN", "TOEDSCRUEL", "GARGANACL", "MABOSSTIFF")
SCARLET_1 = ("GREEDENT", "SCOVILLAIN", "TOEDSCRUEL", "GARGANACL", "CLOYSTER", "MABOSSTIFF")
SCARLET_2 = ("GREEDENT", "GARGANACL", "SCOVILLAIN", "TOEDSCRUEL", "CLOYSTER", "MABOSSTIFF")
LEVELS = (58, 59, 60, 61, 62, 63)


class LighthouseArvenRoster(unittest.TestCase):
    def check(self, *, species=VIOLET, levels=LEVELS, edition="VIOLET",
              encounter=qa.BATTLE, ace_tera="DARK"):
        return qa.compare(edition=edition, encounter=encounter, species=species,
                          ace_tera=ace_tera, levels=levels)

    def test_violet_exact_levels_and_no_assumed_middle_order(self):
        self.assertIs(self.check(), qa.Decision.VIOLET_LEVEL_ROSTER_CONFIRMED)
        self.assertIs(self.check(species=SCARLET_1, levels=(58, 60, 61, 62, 59, 63)),
                      qa.Decision.VIOLET_LEVEL_ROSTER_CONFIRMED)

    def test_other_fights_not_confused_with_first_path_roster(self):
        for encounter in ("first_poco_path_arven_prologue", "academy_ace_arven",
                          "arven_partners_against_titan", "challenge_win"):
            self.assertIs(self.check(encounter=encounter), qa.Decision.UNVERIFIED)

    def test_wrong_species_bookends_duplicate_or_tera_rejected(self):
        for species, tera in ((VIOLET[::-1], "DARK"), (VIOLET[:2] + (VIOLET[1],) + VIOLET[3:], "DARK"),
                              ((*VIOLET[:-1], "SKWOVET"), "DARK"), (VIOLET, "NORMAL")):
            self.assertIs(self.check(species=species, ace_tera=tera), qa.Decision.UNVERIFIED)

    def test_two_scarlet_orders_directly_reported(self):
        for species in (SCARLET_1, SCARLET_2):
            self.assertIs(self.check(edition="SCARLET", species=species, levels=None),
                          qa.Decision.SCARLET_SPECIES_ORDER_WITNESSED)
        self.assertIs(self.check(edition="SCARLET", levels=None),
                      qa.Decision.SCARLET_SPECIES_ORDER_UNVERIFIED)

    def test_no_reusing_inconsistent_first_slot_level_between_editions(self):
        self.assertIs(self.check(edition="SCARLET", species=SCARLET_1,
                                 levels=(61, 60, 61, 62, 59, 63)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(levels=(61, 59, 60, 61, 62, 63)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(edition="SCARLET", levels=LEVELS), qa.Decision.UNVERIFIED)

    def test_missing_levels_or_later_tournament_levels_not_violet_proof(self):
        for levels in (None, (), (67, 67, 67, 67, 67, 68), LEVELS[::-1]):
            self.assertIs(self.check(levels=levels), qa.Decision.UNVERIFIED)
