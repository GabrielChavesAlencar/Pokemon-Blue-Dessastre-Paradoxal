import unittest

import paldea_l01_klawf_first_titan as qa


class KlawfFirstTitan(unittest.TestCase):
    def check(self, trace, *, edition="VIOLET", earlier_titans=0, fed_rider=None):
        return qa.compare(edition=edition, earlier_titans=earlier_titans,
                          trace=trace, fed_rider=fed_rider)

    def test_stable_solo_retreat_then_second_fight_and_victory(self):
        for trace, decision in ((qa.SOLO, qa.Decision.SOLO_RETREAT),
                                (qa.SECOND, qa.Decision.SECOND_BATTLE_ONLY),
                                (qa.WIN, qa.Decision.SECOND_WIN_ONLY),
                                (qa.CAMP, qa.Decision.CAMP_ONLY)):
            self.assertIs(self.check(trace), decision)

    def test_second_fight_needs_separate_herb_and_arven_with_shellder(self):
        invalid = (qa.SECOND[2:], (*qa.SOLO, qa.SECOND[3], qa.SECOND[2], qa.SECOND[4]),
                   (*qa.SOLO, qa.SECOND[2], "arven_joins_with_greedent", qa.SECOND[4]),
                   (*qa.SOLO, "empowered_klawf_defeated"))
        for trace in invalid:
            self.assertIs(self.check(trace), qa.Decision.UNVERIFIED)

    def test_camp_receipts_do_not_grant_dash(self):
        for trace in ((*qa.SOLO, "dash_notification"), (*qa.WIN, *qa.DASH[-2:]),
                      (*qa.CAMP, "dash_notification"), qa.DASH[:-1]):
            self.assertIs(self.check(trace, fed_rider="MIRAIDON"), qa.Decision.UNVERIFIED)
        self.assertIs(self.check(qa.DASH), qa.Decision.UNVERIFIED)

    def test_edition_applies_only_to_its_own_ride_partner(self):
        for edition, rider in (("SCARLET", "KORAIDON"), ("VIOLET", "MIRAIDON")):
            self.assertIs(self.check(qa.DASH, edition=edition, fed_rider=rider),
                          qa.Decision.DASH_WITNESSED)
        self.assertIs(self.check(qa.DASH, edition="VIOLET", fed_rider="KORAIDON"),
                      qa.Decision.UNVERIFIED)
        self.assertIs(self.check(qa.DASH, edition="SCARLET", fed_rider="MIRAIDON"),
                      qa.Decision.UNVERIFIED)

    def test_no_other_titan_order_is_inferred(self):
        for count in (None, -1, 1, 2, 4, False):
            self.assertIs(self.check(qa.DASH, earlier_titans=count, fed_rider="MIRAIDON"),
                          qa.Decision.UNVERIFIED)

    def test_no_repeat_capture_or_frame_claim(self):
        for extra in (qa.DASH[-1], "capture_klawf", "position", "switch_party_ride"):
            self.assertIs(self.check((*qa.DASH, extra), fed_rider="MIRAIDON"),
                          qa.Decision.UNVERIFIED)
