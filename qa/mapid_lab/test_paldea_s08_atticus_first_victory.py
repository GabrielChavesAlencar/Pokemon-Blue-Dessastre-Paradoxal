import unittest

import paldea_s07_navi_youssef_first_barrage as navi
import paldea_s08_atticus_first_victory as a


def prior(**changes):
    evidence = dict(edition="VIOLET", squad="NAVI",
                    gate_opponent=("YOUSSEF", "ACADEMY_STUDENT_NON_MEMBER"),
                    trace=navi.START, slots=(1, 2, 3), rules=(30, 600),
                    mode="LETS_GO_AUTO_BATTLE", result=navi.Clear(30, True, True))
    evidence.update(changes)
    return evidence


class AtticusFirstBoss(unittest.TestCase):
    def compare(self, **changes):
        record = dict(prior=prior(), trace=a.REWARD, roster=a.OBSERVED[0],
                      awards=("POISON_STAR_BADGE", (102, "GUNK_SHOT")))
        record.update(changes)
        return a.compare(**record)

    def test_two_witnessed_middle_orders(self):
        for middle in ((a.MUK, a.CAR), (a.CAR, a.MUK)):
            with self.subTest(middle=middle):
                self.assertIs(self.compare(trace=a.BATTLE, roster=(a.LEAD, *middle, a.STAR),
                                           awards=()), a.Decision.ROSTER)

    def test_ordinary_revavroom_is_not_navi_starmobile(self):
        for roster in ((a.LEAD, a.STAR, a.MUK, a.CAR),
                       (a.LEAD, a.CAR, a.MUK, ("REVAVROOM", 32, "ordinary")),
                       (a.LEAD, a.CAR, a.MUK, ("REVAVROOM", 33, "NAVI_STARMOBILE_POISON")),
                       (a.LEAD, a.CAR, ("MUK", 33, "ordinary"), a.STAR),
                       (a.MUK, a.CAR, a.LEAD, a.STAR)):
            self.assertIs(self.compare(roster=roster), a.Decision.UNVERIFIED)

    def test_gate_only_other_base_uncompleted_or_wrong_actor_cannot_launch_boss_proof(self):
        for record in (prior(result=None), prior(squad="SCHEDAR"),
                       prior(trace=navi.GATE), prior(gate_opponent=("NAVI_GRUNT", "TEAM_STAR"))):
            self.assertIs(self.compare(prior=record), a.Decision.UNVERIFIED)

    def test_intro_winning_and_awards_are_separate(self):
        self.assertIs(self.compare(trace=a.INTRO, roster=(), awards=()), a.Decision.INTRO)
        self.assertIs(self.compare(trace=a.WIN, awards=()), a.Decision.VICTORY)
        self.assertIs(self.compare(), a.Decision.AWARDS)

    def test_missing_repeat_or_premature_awards(self):
        for trace in (a.BATTLE, (*a.BATTLE, "player_loses", *a.REWARD[-3:]),
                      (*a.REWARD, a.REWARD[-1]), a.REWARD[:-2]):
            self.assertIs(self.compare(trace=trace), a.Decision.UNVERIFIED)

    def test_no_gym_badge_lp_supplies_or_wrong_tm(self):
        for gifts in (("POISON_GYM_BADGE", (102, "GUNK_SHOT")),
                      ("POISON_STAR_BADGE", (102, "OTHER")), a.AWARDS + ("LP",),
                      ("POISON_STAR_BADGE", "PENNY_MATERIALS")):
            self.assertIs(self.compare(awards=gifts), a.Decision.UNVERIFIED)
