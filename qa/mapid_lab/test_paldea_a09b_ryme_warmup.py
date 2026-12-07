"""A09b finite QA: test-only reports without physical actors, battles, maps or healing."""
from dataclasses import replace
from itertools import permutations, product
import json
import unittest

import paldea_a09a_montenevera_stage as exterior
import paldea_a09b_ryme_warmup as warm


def started():
    return warm.start(warm.State(), warm.Context.STAGE_HOST,enrolled=True)


def report(state,index=None,outcome=warm.Outcome.WON):
    j=state.wins if index is None else index
    spec=warm.ROUNDS[j]
    return warm.Report(state.attempt,j+1,spec.opponent,spec.format,outcome)


def apply(state,event):
    return warm.accept(state,warm.Context.WARMUP_REPORT,event)


class TestWarmup(unittest.TestCase):
    def test_exact_sequence_and_pairs(self):
        self.assertEqual(tuple((r.opponent,r.opponents,r.level,r.format) for r in warm.ROUNDS),(
            ("tas",{"SHUPPET","GREAVARD"},40,"double"),("lani",{"HAUNTER","MISDREAVUS"},40,"double"),
            ("mc_sledge",{"SABLEYE","DRIFBLIM"},40,"double")))

    def test_enrollment_and_context(self):
        s=warm.State()
        for at in warm.Context:
            self.assertIs(warm.start(s,at,enrolled=False),s)
            self.assertIs(warm.start(s,at,enrolled=1),s)
            if at is not warm.Context.STAGE_HOST:
                self.assertIs(warm.start(s,at,enrolled=True),s)
        self.assertEqual(started(),warm.State(warm.Phase.ACTIVE,1,0))
        self.assertEqual(apply(s,report(started())),warm.Transition(s))

    def test_all_27_result_sequences(self):
        cases=0
        for results in product(warm.Outcome,repeat=3):
            state=started()
            heals=[]
            for ix,outcome in enumerate(results):
                t=apply(state,report(state,index=ix,outcome=outcome))
                state=t.state
                if t.heal_between_rounds:
                    heals.append(ix+1)
            won=all(x is warm.Outcome.WON for x in results)
            self.assertEqual(warm.leader_request_ready(state,warm.Context.GYM_RECEPTION),won)
            self.assertIs(state.phase,warm.Phase.PASSED if won else warm.Phase.ABORTED)
            self.assertEqual(heals,list(range(1,1+next((i for i,x in enumerate(results[:2])
                                                        if x is not warm.Outcome.WON),2))))
            cases+=1
        self.assertEqual(cases,27)

    def test_all_6_round_orders(self):
        for positions in permutations(range(3)):
            s=started()
            for ix in positions:
                s=apply(s,report(s,index=ix)).state
            self.assertEqual(warm.leader_request_ready(s,warm.Context.GYM_RECEPTION),positions==(0,1,2))

    def test_duplicate_and_forged_context_rejected(self):
        s=started()
        first=report(s)
        t=apply(s,first)
        self.assertTrue(t.heal_between_rounds)
        self.assertEqual(apply(t.state,first),warm.Transition(t.state))
        for at in warm.Context:
            if at is not warm.Context.WARMUP_REPORT:
                self.assertEqual(warm.accept(t.state,at,report(t.state)),warm.Transition(t.state))
        for invalid in (replace(first,opponent="ryme"),replace(first,format="single"),
                        replace(first,round_number=True),replace(first,attempt=True),replace(first,outcome="won")):
            self.assertEqual(apply(s,invalid),warm.Transition(s))

    def test_loss_discards_prior_rounds_old_attempt_is_inert(self):
        s=started()
        one=apply(s,report(s)).state
        lost=apply(one,report(one,outcome=warm.Outcome.LOST))
        self.assertEqual(lost,warm.Transition(warm.State(warm.Phase.ABORTED,1,0)))
        retry=warm.start(lost.state,warm.Context.STAGE_HOST,enrolled=True)
        self.assertEqual(retry,warm.State(warm.Phase.ACTIVE,2,0))
        self.assertEqual(apply(retry,report(s)),warm.Transition(retry))
        self.assertEqual(apply(retry,report(retry)).state.wins,1)

    def test_later_reception_only_and_never_duplicate_pass(self):
        s=started()
        for ix in range(3):
            event=report(s,ix)
            t=apply(s,event)
            self.assertEqual(t.heal_between_rounds,ix<2)
            s=t.state
        for at in warm.Context:
            self.assertEqual(warm.leader_request_ready(s,at),at is warm.Context.GYM_RECEPTION)
        self.assertEqual(apply(s,event),warm.Transition(s))
        self.assertIs(warm.start(s,warm.Context.STAGE_HOST,enrolled=True),s)

    def test_impossible_state_is_refused_and_geometry_stays_inert(self):
        for phase,attempt,wins in ((warm.Phase.PASSED,1,2),(warm.Phase.ACTIVE,1,3),
                                   (warm.Phase.ABORTED,1,2),(warm.Phase.READY,1,0)):
            with self.assertRaises(ValueError):
                warm.State(phase,attempt,wins)
        p=exterior.proof()
        self.assertEqual(p["geometry_sha256"],"ccc39f651a2b3029358fcf08a177d643dfcd182c013aa5104b6d80281cb73810")
        self.assertEqual((p["transfers"],p["events"],p["map_allocations"]),(0,0,0))
        self.assertFalse(p["ryme_battle_available"])


if __name__=="__main__":
    outcome=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestWarmup))
    if not outcome.wasSuccessful() or outcome.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A09B_RYME_WARMUP_SOURCE_OK "+json.dumps({
        "rounds":3,"round_order_variants":6,"result_sequences":27,"only_three_ordered_wins_pass":True,
        "healing_between_round_pairs_only":True,"physical_healing_handler":False,"battle_binding":False,
        "runtime_binding":False,"events":0,"map_allocations":0,"reward_binding":False},sort_keys=True))
