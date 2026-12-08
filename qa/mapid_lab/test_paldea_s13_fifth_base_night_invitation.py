import unittest
import paldea_s13_fifth_base_night_invitation as s


class FifthBaseEvidence(unittest.TestCase):
    def compare(self, **changes):
        record = dict(edition="VIOLET", boss_wins=("SEGIN", "SCHEDAR", "NAVI", "RUCHBAH", "CAPH"),
                      fifth_base="CAPH", trace=s.INVITE, reward=s.REWARD, supplies=s.SUPPLY,
                      appointment=s.APPOINTMENT)
        record.update(changes)
        return s.compare(**record)

    def test_two_witnessed_orders_have_a_different_fifth_base(self):
        self.assertIs(self.compare(), s.Decision.NIGHT_INVITATION)
        self.assertIs(self.compare(boss_wins=("SCHEDAR", "NAVI", "RUCHBAH", "CAPH", "SEGIN"),
                                   fifth_base="SEGIN"), s.Decision.NIGHT_INVITATION)

    def test_incomplete_duplicate_unknown_or_mismatched_values_do_not_prove_invitation(self):
        for case in (dict(boss_wins=("SEGIN", "SCHEDAR", "NAVI", "CAPH")),
                     dict(boss_wins=("SEGIN", "SEGIN", "NAVI", "RUCHBAH", "CAPH")),
                     dict(boss_wins=("SEGIN", "SCHEDAR", "CARMEN", "RUCHBAH", "CAPH")),
                     dict(boss_wins=("SEGIN", "NAVI", "SCHEDAR", "RUCHBAH", "CAPH")),
                     dict(fifth_base="SEGIN"), dict(edition="SCARLET")):
            self.assertIs(self.compare(**case), s.Decision.UNVERIFIED)

    def test_distinct_checkpoints_before_invitation(self):
        for trace, reward, supplies, expected in (
                ((), None, None, s.Decision.FIVE_BASES_ONLY),
                (s.CALL, None, None, s.Decision.CALL),
                (s.PHONE, s.REWARD, None, s.Decision.PHONE_REWARDS),
                (s.SUPPLIES, s.REWARD, s.SUPPLY, s.Decision.SUPPLIES)):
            self.assertIs(self.compare(trace=trace, reward=reward, supplies=supplies,
                                       appointment=None), expected)

    def test_20000_lp_and_recipes_are_neither_tm167_nor_clive_payment(self):
        for reward in (("CLIVE", 20000, s.REWARD[2]), ("CASSIOPEIA", 9000, s.REWARD[2]),
                       ("CASSIOPEIA", 20000, "TM167_CLOSE_COMBAT"),
                       ("CASSIOPEIA", 20000.0, s.REWARD[2])):
            self.assertIs(self.compare(reward=reward), s.Decision.UNVERIFIED)

    def test_no_penny_handoff_early_or_duplicate(self):
        self.assertIs(self.compare(supplies=("PENNY", "TM_CRAFTING_MATERIALS")),
                      s.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=(*s.CALL, s.SUPPLIES[-1], *s.INVITE[len(s.CALL):])),
                      s.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=(*s.INVITE, s.INVITE[-1])), s.Decision.UNVERIFIED)

    def test_appointment_is_not_daytime_entrance_or_campaign_clear(self):
        for meeting in (("ACADEMY_SCHOOLYARD", "DAY", ("PLAYER", "CLIVE")),
                        ("ACADEMY_ENTRANCE", "AFTER_DARK", ("PLAYER", "CLIVE")),
                        ("ACADEMY_SCHOOLYARD", "AFTER_DARK", ("PLAYER",))):
            self.assertIs(self.compare(appointment=meeting), s.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=(*s.INVITE, "starfall_street_cleared")),
                      s.Decision.UNVERIFIED)
