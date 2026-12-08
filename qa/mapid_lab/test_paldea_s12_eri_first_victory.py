import unittest
import paldea_s11_caph_carmen_barrage as caph
import paldea_s12_eri_first_victory as e


def prior(**changes):
    log = dict(edition="VIOLET", squad="CAPH", gate_opponent="CARMEN",
               gate_roster=(("CROAGUNK", 54), ("PRIMEAPE", 55)), trace=caph.START,
               slots=(1, 2, 3), rules=(30, 600), mode="LETS_GO",
               result=caph.Clear(30, True, True))
    log.update(changes)
    return log


class EriFirstBoss(unittest.TestCase):
    def compare(self, **changes):
        log = dict(prior=prior(), trace=e.REWARD, roster=e.OBSERVED[0],
                   awards=("FIGHTING_STAR_BADGE", (167, "CLOSE_COMBAT")))
        log.update(changes)
        return e.compare(**log)

    def test_only_caph_barrage_clear_allows_first_boss_appearance(self):
        for p in (prior(result=None), prior(squad="RUCHBAH"), prior(trace=caph.GATE),
                  prior(gate_opponent="ERI")):
            self.assertIs(self.compare(prior=p), e.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=e.INTRO, roster=(), awards=()), e.Decision.INTRO)

    def test_two_violet_orders_and_unknown_order_not_fixed_by_qa(self):
        for roster in e.OBSERVED:
            self.assertIs(self.compare(trace=e.BATTLE, roster=roster, awards=()), e.Decision.ROSTER)
        other = (e.LEAD, e.PASSIMIAN, e.ANNIHILAPE, e.LUCARIO, e.STAR)
        self.assertIs(self.compare(trace=e.BATTLE, roster=other, awards=()), e.Decision.INVENTORY_ONLY)
        self.assertIs(self.compare(roster=other), e.Decision.UNVERIFIED)

    def test_genuine_caph_ace_levels_and_middle_set(self):
        for roster in (e.OBSERVED[0][:-1] + (("REVAVROOM", 56, "ordinary"),),
                       e.OBSERVED[0][:-1] + (("REVAVROOM", 55, "CAPH_STARMOBILE_FIGHTING"),),
                       e.OBSERVED[0][:-1] + (("REVAVROOM", 56, "NAVI_STARMOBILE_POISON"),),
                       (e.LEAD, e.LUCARIO, e.LUCARIO, e.ANNIHILAPE, e.STAR),
                       (e.LEAD, e.LUCARIO, ("PRIMEAPE", 55, "ordinary"), e.ANNIHILAPE, e.STAR)):
            self.assertIs(self.compare(trace=e.BATTLE, roster=roster, awards=()),
                          e.Decision.UNVERIFIED)

    def test_win_and_badge_photo_tm_are_distinct(self):
        self.assertIs(self.compare(trace=e.WIN, awards=()), e.Decision.VICTORY)
        self.assertIs(self.compare(), e.Decision.AWARDS)

    def test_no_awards_premature_after_a_loss_or_twice(self):
        for trace in (e.BATTLE, (*e.BATTLE, "player_loses", *e.REWARD[-3:]),
                      (*e.REWARD, e.REWARD[-1]), e.REWARD[:-2]):
            self.assertIs(self.compare(trace=trace), e.Decision.UNVERIFIED)

    def test_not_gym_prize_supply_handoff_or_campaign_clear(self):
        for awards in (("FIGHTING_GYM_BADGE", (167, "CLOSE_COMBAT")),
                       ("FIGHTING_STAR_BADGE", (167, "OTHER")), (*e.AWARDS, "LP"),
                       ("FIGHTING_STAR_BADGE", "MATERIALS")):
            self.assertIs(self.compare(awards=awards), e.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=(*e.REWARD, "starfall_street_cleared")),
                      e.Decision.UNVERIFIED)
