import unittest

import paldea_s04_schedar_first_barrage as schedar
import paldea_s05_mela_first_victory as mela


def barrage(**changes):
    proof = dict(edition="VIOLET", squad="SCHEDAR", trace=schedar.START,
                 guard_lineup=(("HOUNDOUR", 25),), slots=(1, 2, 3),
                 rules=(30, 600), mode="LETS_GO_AUTO_BATTLE",
                 result=schedar.Proof(30, True, True))
    proof.update(changes)
    return proof


class MelaFirstVictory(unittest.TestCase):
    def compare(self, **changes):
        record = dict(prior=barrage(), trace=mela.REWARD, roster=mela.ROSTER,
                      awards=("FIRE_STAR_BADGE", (38, "FLAME_CHARGE")))
        record.update(changes)
        return mela.compare(**record)

    def test_barrage_is_not_mela_appearance(self):
        self.assertIs(self.compare(trace=(), roster=(), awards=()), mela.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=mela.INTRO, roster=(), awards=()), mela.Decision.APPEARANCE)

    def test_requires_actual_schedar_barrage_clear(self):
        for prior in (barrage(result=None), barrage(squad="SEGIN"),
                      barrage(result=schedar.Proof(29, True, False)), barrage(edition="SCARLET")):
            with self.subTest(prior=prior):
                self.assertIs(self.compare(prior=prior), mela.Decision.UNVERIFIED)

    def test_distinct_roster_victory_and_awards(self):
        self.assertIs(self.compare(trace=mela.BATTLE, awards=()), mela.Decision.ROSTER)
        self.assertIs(self.compare(trace=mela.WIN, awards=()), mela.Decision.VICTORY)
        self.assertIs(self.compare(), mela.Decision.AWARDS)

    def test_no_rescaled_reversed_or_generic_revavroom_roster(self):
        for roster in (mela.ROSTER[::-1], (("TORKOAL", 26, "ordinary"), mela.ROSTER[1]),
                       (mela.ROSTER[0], ("REVAVROOM", 26, "ordinary")),
                       (mela.ROSTER[0], ("CHARCADET", 26, "ordinary")),
                       (mela.ROSTER[0], ("REVAVROOM", 26, "SEGIN_STARMOBILE_DARK"))):
            with self.subTest(roster=roster):
                self.assertIs(self.compare(roster=roster), mela.Decision.UNVERIFIED)

    def test_no_award_before_win_after_loss_or_twice(self):
        for trace in (mela.BATTLE, (*mela.BATTLE, "player_loses", *mela.REWARD[-3:]),
                      (*mela.REWARD, mela.REWARD[-1]), mela.REWARD[:-2]):
            with self.subTest(trace=trace):
                self.assertIs(self.compare(trace=trace), mela.Decision.UNVERIFIED)

    def test_gym_currency_and_penny_materials_are_not_boss_gifts(self):
        for awards in (("FIRE_GYM_BADGE", (38, "FLAME_CHARGE")),
                       ("FIRE_STAR_BADGE", (38, "WILL_O_WISP")), mela.AWARDS + ("LP",),
                       ("FIRE_STAR_BADGE", "PENNY_TM_MATERIALS")):
            with self.subTest(awards=awards):
                self.assertIs(self.compare(awards=awards), mela.Decision.UNVERIFIED)
