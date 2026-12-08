from dataclasses import replace
import unittest

import paldea_l02_witnessed_titan_abilities as qa


class WitnessedTitanAbilities(unittest.TestCase):
    def check(self, beats=qa.BEATS, edition="VIOLET"):
        return qa.compare(edition=edition, beats=beats)

    def test_same_playthrough_all_prefixes_and_distinct_checkpoints(self):
        for size, result in enumerate(qa.OBSERVATIONS, 1):
            self.assertIs(self.check(qa.BEATS[:size]), result)

    def test_notice_requires_observed_titan_sandwich_and_ability(self):
        for i, fields in ((0, {"titan": "BOMBIRDIER"}), (1, {"donated_sandwich_to": ""}),
                          (3, {"displayed_ability": "HIGH_JUMP"})):
            beats = list(qa.BEATS)
            beats[i] = replace(beats[i], **fields)
            self.assertIs(self.check(tuple(beats)), qa.Decision.UNVERIFIED)

    def test_cannot_backdate_swim_to_two_titans_or_forward_water_use(self):
        self.assertIs(self.check((qa.DASH, qa.HIGH_JUMP, qa.WATER_TRAVEL)), qa.Decision.UNVERIFIED)
        self.assertIs(self.check((qa.DASH, qa.HIGH_JUMP, qa.NO_SWIM, qa.WATER_TRAVEL)),
                      qa.Decision.UNVERIFIED)

    def test_does_not_claim_all_titan_orders_or_generic_count_rewards(self):
        for beats in ((), (qa.DASH, qa.SWIM, qa.HIGH_JUMP), ("first_titan", "second_titan",
                      "third_titan"), (qa.DASH, qa.HIGH_JUMP, qa.SWIM)):
            self.assertIs(self.check(beats), qa.Decision.UNVERIFIED)

    def test_scarlet_or_a_different_ride_partner_is_not_this_evidence(self):
        self.assertIs(self.check(edition="SCARLET"), qa.Decision.UNVERIFIED)
        foreign_ride = replace(qa.DASH, donated_sandwich_to="KORAIDON")
        self.assertIs(self.check((foreign_ride, *qa.BEATS[1:])), qa.Decision.UNVERIFIED)

    def test_does_not_assert_dash_retention_remount_items_or_capture(self):
        for unwitnessed in ("dash_still_works", "replace_miraidon",
                            "give_surf_hm", "catch_bombirdier", qa.SWIM):
            self.assertIs(self.check((*qa.BEATS, unwitnessed)), qa.Decision.UNVERIFIED)
