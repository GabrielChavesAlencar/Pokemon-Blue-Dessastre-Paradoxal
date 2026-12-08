import unittest
import paldea_z01_zero_gate_invitation as z


class ZeroGateInvitation(unittest.TestCase):
    def compare(self, before, closing, trace, destination="ZERO_GATE", edition="VIOLET"):
        return z.compare(edition=edition, finished_before=frozenset(before), closing=closing,
                         trace=trace, destination=destination)

    def test_legends_clear_alone_only_requests_allies_at_lighthouse(self):
        self.assertIs(self.compare((), z.LEGENDS, z.PARTIAL, None), z.Decision.RECRUITMENT_ONLY)
        self.assertIs(self.compare((), z.LEGENDS, z.PARTIAL), z.Decision.UNVERIFIED)
        self.assertIs(self.compare((), z.LEGENDS, z.LIGHTHOUSE), z.Decision.UNVERIFIED)

    def test_phone_after_street_last_and_after_road_last(self):
        self.assertIs(self.compare((z.LEGENDS, z.VICTORY), z.STARFALL, z.STARFALL_PHONE),
                      z.Decision.PHONE_INVITATION)
        self.assertIs(self.compare((z.LEGENDS, z.STARFALL), z.VICTORY, z.VICTORY_PHONE),
                      z.Decision.PHONE_INVITATION)

    def test_lighthouse_invites_before_card_when_legends_last_in_both_editions(self):
        for edition in ("SCARLET", "VIOLET"):
            with self.subTest(edition=edition):
                self.assertIs(self.compare((z.VICTORY, z.STARFALL), z.LEGENDS, z.LIGHTHOUSE,
                                           edition=edition), z.Decision.LIGHTHOUSE_INVITATION)
        self.assertIs(self.compare((z.VICTORY, z.STARFALL), z.LEGENDS, z.LIGHTHOUSE[1:] + z.LIGHTHOUSE[:1]),
                      z.Decision.UNVERIFIED)

    def test_no_credit_for_repeated_route_or_champion_rank_without_final_nemona(self):
        for before in ((z.LEGENDS, z.STARFALL), (z.LEGENDS,), (z.LEGENDS, "GEETA_CHAMPION_RANK")):
            self.assertIs(self.compare(before, z.STARFALL, z.STARFALL_PHONE), z.Decision.UNVERIFIED)

    def test_destination_and_medium_are_not_interchangeable(self):
        self.assertIs(self.compare((z.LEGENDS, z.VICTORY), z.STARFALL, z.STARFALL_PHONE, "ZERO_LAB"),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.compare((z.LEGENDS, z.VICTORY), z.STARFALL, z.LIGHTHOUSE),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.compare((z.LEGENDS, z.STARFALL), z.VICTORY, z.VICTORY_PHONE, edition="SCARLET"),
                      z.Decision.UNVERIFIED)

    def test_does_not_credit_arrival_entry_or_repeat_invitation(self):
        for extra in ("player_arrives_at_zero_gate", "area_zero_open", "area_zero_entered",
                      z.STARFALL_PHONE[-1]):
            self.assertIs(self.compare((z.LEGENDS, z.VICTORY), z.STARFALL, (*z.STARFALL_PHONE, extra)),
                          z.Decision.UNVERIFIED)
