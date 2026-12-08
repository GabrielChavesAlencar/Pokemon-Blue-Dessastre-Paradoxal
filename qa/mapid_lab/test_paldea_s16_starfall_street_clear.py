import unittest
from test_paldea_s15_penny_schoolyard_first_battle import entrance
import paldea_s15_penny_schoolyard_first_battle as p
import paldea_s16_starfall_street_clear as s


def encounter(**changes):
    data = dict(prior=entrance(), edition="VIOLET", place="ACADEMY_SCHOOLYARD",
                scene="AFTER_DARK", opponent="PENNY", recorder="CLIVE", trace=p.BATTLE,
                lead=p.LEAD, middle=tuple((species, 62) for species in p.OBSERVED_ORDERS[0]),
                ace=p.ACE)
    data.update(changes)
    return data


class StarfallClosure(unittest.TestCase):
    def compare(self, trace, *, prior=None, reward=None):
        return s.compare(prior=encounter() if prior is None else prior, trace=trace, reward=reward)

    def test_real_penny_battle_required_before_win(self):
        self.assertIs(self.compare(s.WIN), s.Decision.PENNY_VICTORY)
        for prior in (encounter(trace=p.MEETING, lead=None, middle=(), ace=None),
                      encounter(place="ACADEMY_FRONT_DOOR"),
                      encounter(opponent="DIRECTOR_CLAVELL")):
            self.assertIs(self.compare(s.CLEAR, prior=prior, reward=s.REWARD),
                          s.Decision.UNVERIFIED)
        self.assertIs(self.compare((), reward=None), s.Decision.UNVERIFIED)

    def test_schoolyard_reconciliation_is_not_story_clear(self):
        self.assertIs(self.compare(s.RESOLUTION), s.Decision.ACADEMY_RESOLUTION)
        for prefix in (s.WIN, s.RESOLUTION):
            self.assertIs(self.compare((*prefix, s.CLEAR[-1]), reward=s.REWARD),
                          s.Decision.UNVERIFIED)

    def test_stairs_gift_and_clear_card_are_separate(self):
        self.assertIs(self.compare(s.GIFT, reward=s.REWARD), s.Decision.DRACO_METEOR_GIFT)
        self.assertIs(self.compare(s.CLEAR, reward=s.REWARD), s.Decision.STARFALL_CLEAR)
        self.assertIs(self.compare((*s.GIFT, s.CLEAR[-1]), reward=s.REWARD),
                      s.Decision.UNVERIFIED)

    def test_no_gift_at_schoolyard_or_from_other_actor_or_wrong_tm(self):
        for reward in (None, ("CLAVELL", "ACADEMY_FRONT_STAIRS", 169, "DRACO_METEOR"),
                       ("PENNY", "ACADEMY_SCHOOLYARD", 169, "DRACO_METEOR"),
                       ("PENNY", "ACADEMY_FRONT_STAIRS", 167, "CLOSE_COMBAT")):
            self.assertIs(self.compare(s.CLEAR, reward=reward), s.Decision.UNVERIFIED)
        self.assertIs(self.compare(s.WIN, reward=s.REWARD), s.Decision.UNVERIFIED)

    def test_reject_skipped_office_call_loss_or_repeat_in_same_trace(self):
        for trace in (s.CLEAR[:7] + s.CLEAR[8:], s.CLEAR[:6] + s.CLEAR[7:],
                      ("player_loses_to_penny", *s.CLEAR[1:]), (*s.CLEAR, s.CLEAR[-1]),
                      (*s.CLEAR[:-2], s.GIFT[-1], *s.CLEAR[-2:])):
            self.assertIs(self.compare(trace, reward=s.REWARD), s.Decision.UNVERIFIED)

    def test_story_clear_does_not_credit_other_routes_or_area_zero(self):
        for event in ("victory_road_clear_card", "path_of_legends_clear_card",
                      "arven_invites_to_zero_gate", "area_zero_open", "area_zero_entered"):
            self.assertIs(self.compare((*s.CLEAR, event), reward=s.REWARD),
                          s.Decision.UNVERIFIED)
