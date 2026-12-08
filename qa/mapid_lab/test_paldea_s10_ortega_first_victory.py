import unittest

import paldea_s09_ruchbah_harrington_barrage as gate
import paldea_s10_ortega_first_victory as o


def prior(**changes):
    record = dict(edition="VIOLET", squad="RUCHBAH", gate_opponent="HARRINGTON",
                  gate_roster=(("MORGREM", 48), ("HATTREM", 49)),
                  trace=gate.START, slots=(1, 2, 3), rules=(30, 600),
                  mode="LETS_GO", result=gate.Clear(30, True, True))
    record.update(changes)
    return record


class FirstOrtegaEvidence(unittest.TestCase):
    def compare(self, **changes):
        record = dict(prior=prior(), trace=o.REWARD, roster=o.WITNESSED_ORDER,
                      awards=("FAIRY_STAR_BADGE", (79, "DAZZLING_GLEAM")))
        record.update(changes)
        return o.compare(**record)

    def test_barrage_clear_required_and_not_yet_boss_appearance(self):
        for p in (prior(result=None), prior(squad="NAVI"), prior(trace=gate.GATE),
                  prior(gate_opponent="RUCHBAH_GRUNT")):
            self.assertIs(self.compare(prior=p), o.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=(), roster=(), awards=()), o.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=o.INTRO, roster=(), awards=()), o.Decision.APPEARANCE)

    def test_known_inventory_does_not_force_middle_order(self):
        self.assertIs(self.compare(trace=o.BATTLE, awards=()), o.Decision.OBSERVED_ROSTER)
        self.assertIs(self.compare(trace=o.BATTLE, awards=(),
                                   roster=o.UNATTESTED_ORDER_SAME_INVENTORY),
                      o.Decision.INVENTORY_ONLY)

    def test_wrong_level_or_starmobile_or_tutor_roster_not_same_inventory(self):
        for roster in ((o.LEAD, o.WIGGLYTUFF, o.DACHSBUN, ("REVAVROOM", 50, "ordinary")),
                       (o.LEAD, o.WIGGLYTUFF, ("DACHSBUN", 50, "ordinary"), o.STAR),
                       (o.LEAD, o.WIGGLYTUFF, o.DACHSBUN,
                        ("REVAVROOM", 50, "NAVI_STARMOBILE_POISON")),
                       o.WITNESSED_ORDER[::-1], gate.ROSTER):
            self.assertIs(self.compare(trace=o.BATTLE, roster=roster, awards=()),
                          o.Decision.UNVERIFIED)

    def test_win_and_fairy_badge_photo_tm_are_distinct(self):
        self.assertIs(self.compare(trace=o.WIN, awards=()), o.Decision.VICTORY)
        self.assertIs(self.compare(), o.Decision.AWARDS)

    def test_no_award_before_win_after_loss_with_unverified_order_or_twice(self):
        for trace in (o.BATTLE, (*o.BATTLE, "player_loses", *o.REWARD[-3:]),
                      (*o.REWARD, o.REWARD[-1]), o.REWARD[:-2]):
            self.assertIs(self.compare(trace=trace), o.Decision.UNVERIFIED)
        self.assertIs(self.compare(roster=o.UNATTESTED_ORDER_SAME_INVENTORY),
                      o.Decision.UNVERIFIED)

    def test_lp_materials_and_other_tm_are_not_ortega_awards(self):
        for awards in (("FAIRY_GYM_BADGE", (79, "DAZZLING_GLEAM")),
                       ("FAIRY_STAR_BADGE", (79, "OTHER")),
                       ("FAIRY_STAR_BADGE", "PENNY_MATERIALS"), (*o.AWARDS, "LP")):
            self.assertIs(self.compare(awards=awards), o.Decision.UNVERIFIED)
