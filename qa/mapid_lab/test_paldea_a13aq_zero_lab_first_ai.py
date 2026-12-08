"""Four independent documented play traces; no runtime battle invocation."""
from dataclasses import replace
import unittest

from paldea_a13ap_zero_lab_pedestal import Edition, Opponent, Site
from paldea_a13aq_zero_lab_first_ai import Audit, Member, Species as S, compare


class FirstAIRosterTest(unittest.TestCase):
    def audit(self, edition, opponent, trace, site=Site.STORY_PEDESTAL):
        return compare(edition, site, opponent, trace)

    def members(self, species):
        return tuple(Member(p, 67 if i == 5 else 66) for i, p in enumerate(species))

    def setUp(self):
        self.s1 = self.members((S.SLITHER_WING, S.BRUTE_BONNET, S.SANDY_SHOCKS,
                                S.SCREAM_TAIL, S.FLUTTER_MANE, S.ROARING_MOON))
        self.s2 = self.members((S.SLITHER_WING, S.BRUTE_BONNET, S.SCREAM_TAIL,
                                S.FLUTTER_MANE, S.SANDY_SHOCKS, S.ROARING_MOON))
        self.v1 = self.members((S.IRON_MOTH, S.IRON_THORNS, S.IRON_JUGULIS,
                                S.IRON_BUNDLE, S.IRON_HANDS, S.IRON_VALIANT))
        self.v2 = self.members((S.IRON_MOTH, S.IRON_JUGULIS, S.IRON_HANDS,
                                S.IRON_THORNS, S.IRON_BUNDLE, S.IRON_VALIANT))

    def test_scarlet_two_observed_orders(self):
        self.assertEqual(self.audit(Edition.SCARLET, Opponent.SADA, self.s1),
                         Audit(True, True, "scarlet_yukisiro_204_205"))
        self.assertEqual(self.audit(Edition.SCARLET, Opponent.SADA, self.s2),
                         Audit(True, True, "scarlet_unovia_log_p94"))
        self.assertNotEqual(self.s1[2:5], self.s2[2:5])

    def test_violet_two_observed_orders(self):
        self.assertEqual(self.audit(Edition.VIOLET, Opponent.TURO, self.v1),
                         Audit(True, True, "violet_blackjack_part22"))
        self.assertEqual(self.audit(Edition.VIOLET, Opponent.TURO, self.v2),
                         Audit(True, True, "violet_detectivetogekiss_retry"))
        self.assertNotEqual(self.v1[1], self.v2[1])

    def test_new_middle_permutation_not_mislabeled_as_source_trace(self):
        t = self.s1[:1] + self.s1[2:3] + self.s1[1:2] + self.s1[3:]
        self.assertEqual(self.audit(Edition.SCARLET, Opponent.SADA, t), Audit(True, True))
        t = self.v1[:1] + self.v1[2:3] + self.v1[1:2] + self.v1[3:]
        self.assertEqual(self.audit(Edition.VIOLET, Opponent.TURO, t), Audit(True, True))

    def test_an_endpoint_swap_is_not_an_observed_boundary(self):
        self.assertEqual(self.audit(Edition.SCARLET, Opponent.SADA,
                                    self.s1[1:2] + self.s1[:1] + self.s1[2:]),
                         Audit(True, False))
        self.assertEqual(self.audit(Edition.VIOLET, Opponent.TURO,
                                    self.v1[:-2] + self.v1[-1:] + self.v1[-2:-1]),
                         Audit(True, False))

    def test_missing_duplicate_wrong_level_and_type(self):
        for bad in (self.v1[:-1], self.v1 + self.v1[:1], self.v1[:5] + self.v1[:1],
                    self.v1[:5] + (replace(self.v1[-1], level=66),),
                    (replace(self.v1[0], level=66.0),) + self.v1[1:],
                    (replace(self.v1[0], species="Iron Moth"),) + self.v1[1:],
                    list(self.v1)):
            self.assertEqual(self.audit(Edition.VIOLET, Opponent.TURO, bad), Audit())

    def test_later_protocol_never_matches_first_battle(self):
        for edition, first, trace in ((Edition.SCARLET, Opponent.SADA, self.s1),
                                      (Edition.VIOLET, Opponent.TURO, self.v1)):
            self.assertEqual(self.audit(edition, Opponent.PARADISE_PROTOCOL, trace), Audit())
            self.assertEqual(self.audit(edition, first, trace, Site.UNDERDEPTHS), Audit())
            self.assertEqual(self.audit(edition, first, trace, Site.WORK_ROOM), Audit())
        self.assertEqual(self.audit(Edition.SCARLET, Opponent.TURO, self.s1), Audit())
        self.assertEqual(self.audit(Edition.SCARLET, Opponent.SADA, self.v1), Audit())


if __name__ == "__main__":
    unittest.main(verbosity=2)
