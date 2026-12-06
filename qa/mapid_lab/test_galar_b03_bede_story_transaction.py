from dataclasses import replace
import unittest

from galar_b03_bede_story_transaction import Contact, MARKER, Model, Observation, PHASES, TEAM, TYPE
from galar_b03_story_requirements import CLOSED_SCOPE, STAGES, template

CASE = "disposable-fixture-bede"
MINE, ROUTE = (7026, (37, 1), "north"), (7014, (35, 34), "south")


class BedeStoryTransaction(unittest.TestCase):
    def setUp(self):
        self.owner, self.actor, self.battle = object(), object(), object()
        self.contact = Contact(self.owner, self.actor, (7026, 1, "Bede", (37, 6), "trainer_PSYCHIC_M"),
                               (7026, (37, 7), "north"), "action")
        self.pre = [template(stage, case=CASE) for stage in STAGES[:2]]
        self.win = [Observation(self.owner, self.actor, self.battle, phase, code)
                    for phase, code in zip(PHASES, (0, 1, 1, 1))]

    def model(self, **overrides):
        args = dict(case=CASE, owner=self.owner, actor=self.actor, mode="owned_new_story",
                    region="galar", prerequisites=self.pre)
        args.update(overrides)
        return Model(**args)

    def begin(self, model, contact=None, **overrides):
        args = dict(accepted=True, trainer=(TYPE, "Bede"), roster=TEAM, battle=self.battle)
        args.update(overrides)
        return model.begin(contact or self.contact, **args)

    def bind(self, model, observations):
        return [replace(o, scope=model.witness_scope) for o in observations]

    def cross(self, model, departure=MINE, landing=ROUTE[:2], **overrides):
        args = dict(owner=self.owner, mode="owned_new_story", region="galar", label="mine_r04",
                    departure=departure, landing=landing)
        args.update(overrides)
        return model.observe_crossing(**args)

    def test_the_model_recognizes_one_win_and_both_owned_crossing_directions(self):
        m = self.model()
        self.assertFalse(self.cross(m))
        self.assertTrue(self.begin(m))
        self.assertFalse(self.begin(m))
        self.assertTrue(m.finish(self.contact, self.bind(m,self.win)))
        self.assertFalse(self.cross(m, ROUTE, MINE[:2]))
        self.assertTrue(self.cross(m))
        self.assertTrue(self.cross(m, ROUTE, MINE[:2]))
        self.assertFalse(self.begin(m))
        self.assertFalse(m.finish(self.contact, self.bind(m,self.win)))
        self.assertEqual(m.report(), dict(marker=MARKER, source_only=True, fixture_wins=1,
            fixture_arrivals=1, production_openings=dict.fromkeys(CLOSED_SCOPE, False),
            live_receipts=0, events_installed=0, grants=0, saves_written=0))

    def test_no_story_owner_mode_region_or_verified_prior_order_no_eligibility(self):
        for rejected in (dict(mode="visitor"), dict(mode="battle"), dict(mode="legacy"),
                         dict(region="hoenn"), dict(owner=None), dict(owner=object()),
                         dict(prerequisites=self.pre[:1]), dict(prerequisites=self.pre[::-1]),
                         dict(prerequisites=[replace(self.pre[0], map_context=7002), self.pre[1]]),
                         dict(prerequisites=[self.pre[0], replace(self.pre[1], case="another")])):
            with self.subTest(rejected=rejected):
                self.assertFalse(self.begin(self.model(**rejected)))
        with self.assertRaisesRegex(ValueError, "only synthetic"):
            self.model(case="production")

    def test_touch_remote_wrong_direction_and_other_bede_refused(self):
        for wrong in (replace(self.contact, input_kind="touch"),
                      replace(self.contact, mode="battle"),
                      replace(self.contact, region="hoenn"),
                      replace(self.contact, pose=(7026, (37, 8), "north")),
                      replace(self.contact, pose=(7026, (37, 7), "south")),
                      replace(self.contact, pose=(7027, (37, 7), "north")),
                      replace(self.contact, event=(7027, 1, "Bede", (37, 6), "trainer_PSYCHIC_M")),
                      replace(self.contact, event=(7026, 2, "Bede", (37, 6), "trainer_PSYCHIC_M")),
                      replace(self.contact, actor=object())):
            with self.subTest(wrong=wrong):
                self.assertFalse(self.begin(self.model(), contact=wrong))

    def test_decline_or_other_trainer_or_changed_roster_never_starts(self):
        m = self.model()
        for rejected in (dict(accepted=False), dict(accepted=1), dict(trainer=(TYPE, "Hop")),
                         dict(roster=TEAM[::-1]), dict(battle=None)):
            self.assertFalse(self.begin(m, **rejected))
        self.assertFalse(m.finish(self.contact, self.bind(m,self.win)))
        self.assertFalse(self.cross(m))

    def test_lost_contact_consumes_attempt_and_cannot_be_replayed(self):
        m = self.model()
        self.assertTrue(self.begin(m))
        self.assertFalse(m.finish(replace(self.contact, actor=object()), self.bind(m,self.win)))
        self.assertFalse(m.finish(self.contact, self.bind(m,self.win)))
        self.assertFalse(self.begin(m))  # replay of the consumed battle object
        self.assertFalse(self.cross(m))

    def test_complete_loss_cancel_or_mixed_evidence_denied_and_fresh_win_is_possible(self):
        negatives = (
            self.win[:1] + [replace(o, decision=2) for o in self.win[1:]],
            self.win[:3],
            self.win[:3] + [replace(self.win[3], decision=0)],
            self.win[:3] + [replace(self.win[3], decision=True)],
            self.win[:2] + [replace(self.win[2], battle=object()), self.win[3]],
            self.win[:2] + [replace(self.win[2], owner=object()), self.win[3]],
            self.win[:2] + [replace(self.win[2], actor=object()), self.win[3]],
            self.win[:1] + [self.win[2], self.win[1], self.win[3]],
        )
        m = self.model()
        for evidence in negatives:
            fresh = object()
            self.assertTrue(self.begin(m, battle=fresh))
            remapped = [replace(o, battle=fresh) if o.battle is self.battle else o for o in evidence]
            self.assertFalse(m.finish(self.contact, self.bind(m,remapped)))
            self.assertFalse(self.cross(m))
        self.assertTrue(self.begin(m))
        self.assertTrue(m.finish(self.contact, self.bind(m,self.win)))

    def test_other_routes_wrong_owner_or_destination_cannot_claim_arrival(self):
        m = self.model()
        self.assertTrue(self.begin(m))
        self.assertTrue(m.finish(self.contact, self.bind(m,self.win)))
        self.assertFalse(self.cross(m, owner=object()))
        self.assertFalse(self.cross(m, mode="visitor"))
        self.assertFalse(self.cross(m, region="kanto"))
        self.assertFalse(self.cross(m, label="mine_r03_cliff"))
        self.assertFalse(self.cross(m, label="r04_turffield"))
        self.assertFalse(self.cross(m, (7026, (37, 1), "south")))
        self.assertFalse(self.cross(m, MINE, (7014, (34, 34))))
        self.assertFalse(self.cross(m, ROUTE, MINE[:2]))
        self.assertEqual(m.report()["fixture_arrivals"], 0)
        self.assertFalse(any(m.report()["production_openings"].values()))


    def test_same_battle_witness_cannot_cross_a_different_fixture(self):
        origin = self.model()
        next_case = CASE + "-second"
        second = self.model(case=next_case, prerequisites=[template(s,case=next_case) for s in STAGES[:2]])
        self.assertTrue(self.begin(origin))
        witness = self.bind(origin,self.win)
        self.assertTrue(origin.finish(self.contact,witness))
        self.assertTrue(self.begin(second))
        self.assertFalse(second.finish(self.contact,witness))
        self.assertFalse(self.cross(second))
        self.assertEqual(second.report()["fixture_wins"],0)

    def test_repeating_same_mine_seam_does_not_duplicate_credit(self):
        m = self.model()
        self.assertTrue(self.begin(m))
        self.assertTrue(m.finish(self.contact,self.bind(m,self.win)))
        for _ in range(3):
            self.assertTrue(self.cross(m))
            self.assertTrue(self.cross(m, ROUTE, MINE[:2]))
            self.assertEqual(m.report()["fixture_arrivals"],1)
            self.assertEqual(m.report()["live_receipts"],0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
