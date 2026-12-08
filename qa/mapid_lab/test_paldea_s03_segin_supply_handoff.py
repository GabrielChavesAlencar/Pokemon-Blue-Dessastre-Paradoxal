import unittest

import paldea_s01_segin_first_barrage as barrage
import paldea_s02_giacomo_first_victory as boss
import paldea_s03_segin_supply_handoff as reward


def first_giacomo(**changes):
    prior = dict(edition="VIOLET", squad="SEGIN", pre_trace=barrage.START,
                 party_slots=barrage.PARTY_SLOTS, announced_rules=barrage.RULES,
                 barrage_result=barrage.Result(30, 300000, True),
                 trace=boss.AWARD, roster=boss.ROSTER, awards=boss.AWARDS)
    prior.update(changes)
    return prior


class SeginSupplyHandoff(unittest.TestCase):
    def compare(self, **changes):
        case = dict(prior=first_giacomo(), bases_cleared=1, trace=reward.COMPLETE,
                    phone_reward=("CASSIOPEIA_PHONE", "LP", 5000),
                    supplies=("PENNY_SUPPLY_UNIT", "TM_CRAFTING_MATERIALS"))
        case.update(changes)
        return reward.compare(**case)

    def test_call_is_not_payment(self):
        self.assertIs(self.compare(trace=reward.CALL, phone_reward=None, supplies=None),
                      reward.Decision.CALL_WITNESSED)

    def test_phone_and_materials_are_separate(self):
        self.assertIs(self.compare(trace=reward.PHONE, supplies=None),
                      reward.Decision.PHONE_REWARD_WITNESSED)
        self.assertIs(self.compare(), reward.Decision.MATERIALS_WITNESSED)

    def test_cannot_skip_s02_or_reuse_barrage(self):
        for prior in (first_giacomo(trace=boss.WIN, awards=()),
                      first_giacomo(barrage_result=None), first_giacomo(squad="SCHEDAR"),
                      first_giacomo(edition="SCARLET")):
            with self.subTest(prior=prior):
                self.assertIs(self.compare(prior=prior), reward.Decision.UNVERIFIED)

    def test_other_base_orders_and_unknown_counts_are_outside_proof(self):
        for count in (0, 2, 5, True, None):
            with self.subTest(count=count):
                self.assertIs(self.compare(bases_cleared=count), reward.Decision.UNVERIFIED)

    def test_no_swapped_giver_wrong_currency_or_reward_aliasing(self):
        for changes in (dict(phone_reward=("PENNY_SUPPLY_UNIT", "LP", 5000)),
                        dict(phone_reward=("CASSIOPEIA_PHONE", "MONEY", 5000)),
                        dict(phone_reward=("CASSIOPEIA_PHONE", "LP", 5000.0)),
                        dict(phone_reward=("CASSIOPEIA_PHONE", "LP", 6000)),
                        dict(supplies=("ARVEN", "TM_CRAFTING_MATERIALS")),
                        dict(supplies=("PENNY_SUPPLY_UNIT", "TM062_FOUL_PLAY"))):
            with self.subTest(changes=changes):
                self.assertIs(self.compare(**changes), reward.Decision.UNVERIFIED)

    def test_no_premature_or_duplicate_materials(self):
        for trace in (reward.CALL, reward.PHONE, (*reward.PHONE, reward.PHONE[-1]),
                      (*reward.COMPLETE, reward.COMPLETE[-1]),
                      (*reward.CALL, reward.COMPLETE[-1], *reward.PHONE[-2:])):
            with self.subTest(trace=trace):
                self.assertIs(self.compare(trace=trace), reward.Decision.UNVERIFIED)


if __name__ == "__main__":
    unittest.main()
