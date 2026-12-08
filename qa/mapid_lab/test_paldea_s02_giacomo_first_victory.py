"""Deterministic evidence checks, not claims of stock refusal or persistence."""
import unittest

import paldea_s01_segin_first_barrage as stage
import paldea_s02_giacomo_first_victory as boss


class SeginFirstBoss(unittest.TestCase):
    def compare(self, **changes):
        data = dict(edition="VIOLET", squad="SEGIN", pre_trace=stage.START,
                    party_slots=(1, 2, 3), announced_rules=(30, 600000),
                    barrage_result=stage.Result(30, 300000, True),
                    trace=boss.AWARD, roster=boss.ROSTER, awards=boss.AWARDS)
        data.update(changes)
        return boss.compare(**data)

    def test_barrage_is_not_already_boss_intro(self):
        self.assertIs(self.compare(trace=(), roster=(), awards=()), boss.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=boss.INTRO, roster=(), awards=()),
                      boss.Decision.BOSS_INTRO_WITNESSED)

    def test_both_recordings_match_first_boss_roster(self):
        for edition in ("SCARLET", "VIOLET"):
            with self.subTest(edition=edition):
                self.assertIs(self.compare(edition=edition, trace=boss.BATTLE, awards=()),
                              boss.Decision.BOSS_ROSTER_WITNESSED)

    def test_clear_requires_actual_segin_barrage(self):
        for changes in (dict(pre_trace=stage.GUARD), dict(barrage_result=None),
                        dict(barrage_result=stage.Result(29, 300000, False)),
                        dict(party_slots=(2, 3, 4)), dict(announced_rules=(30, 300000)),
                        dict(squad="SCHEDAR")):
            with self.subTest(changes=changes):
                self.assertIs(self.compare(**changes), boss.Decision.UNVERIFIED)

    def test_not_reversed_plain_revavroom_wrong_level_or_rematch(self):
        for roster in (boss.ROSTER[::-1],
                       (("PAWNIARD", 22, "ordinary"), boss.ROSTER[1]),
                       (boss.ROSTER[0], ("REVAVROOM", 20, "ordinary")),
                       (("KINGAMBIT", 65, "ordinary"), boss.ROSTER[1])):
            with self.subTest(roster=roster):
                self.assertIs(self.compare(roster=roster), boss.Decision.UNVERIFIED)

    def test_first_victory_and_observed_awards_are_distinct(self):
        self.assertIs(self.compare(trace=boss.WIN, awards=()),
                      boss.Decision.BOSS_VICTORY_WITNESSED)
        self.assertIs(self.compare(), boss.Decision.BOSS_AWARDS_WITNESSED)
        self.assertIs(self.compare(edition="SCARLET"), boss.Decision.UNVERIFIED)

    def test_missing_wrong_duplicate_or_premature_gifts_are_unverified(self):
        for changes in (dict(trace=boss.BATTLE), dict(trace=boss.AWARD[:-2]),
                        dict(trace=(*boss.AWARD, boss.AWARD[-1])),
                        dict(awards=("DARK_STAR_BADGE", (62, "OTHER"))),
                        dict(awards=("GYM_BADGE", (62, "FOUL_PLAY"))),
                        dict(trace=(*boss.BATTLE, "player_loses", *boss.AWARD[-3:]))):
            with self.subTest(changes=changes):
                self.assertIs(self.compare(**changes), boss.Decision.UNVERIFIED)


if __name__ == "__main__":
    unittest.main()
