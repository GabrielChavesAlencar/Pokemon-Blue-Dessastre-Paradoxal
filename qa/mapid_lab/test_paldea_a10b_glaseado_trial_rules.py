"""Finite A10b proofs using artificial gate manifests, not A10a world coordinates."""
from dataclasses import replace
from itertools import product
import json
import unittest

import paldea_a10a_glaseado_ski as geometry
import paldea_a10b_glaseado_trial_rules as rules

GATES=("fixture-n","fixture-k","fixture-q")


def launch(token="test-attempt"):
    return rules.start(rules.Context.GYM_STARTER,enrolled=True,ride="KORAIDON",token=token,gate_manifest=GATES)


def report(trial,elapsed,hits):
    return rules.Report(trial.token,True,elapsed,tuple(zip(GATES,hits)))


def finish(trial,elapsed,hits):
    return rules.finish(trial,rules.Context.GYM_FINISH,report(trial,elapsed,hits))


class TestTrial(unittest.TestCase):
    def test_verified_constants_and_raw_millisecond_arithmetic(self):
        self.assertEqual((rules.BUDGET_MS,rules.MISSED_GATE_MS),(90000,5000))
        self.assertEqual(rules.score(74_999,3),rules.Score(rules.Result.WITHIN,74_999,3,89_999))
        self.assertEqual(rules.score(75_001,3),rules.Score(rules.Result.OVER,75_001,3,90_001))

    def test_gate_penalty_can_fail_or_still_allow_test(self):
        t=launch()
        fast=finish(t,81_123,(True,False,True))
        slow=finish(t,86_123,(True,False,True))
        self.assertIs(fast.result.result,rules.Result.WITHIN)
        self.assertIs(slow.result.result,rules.Result.OVER)

    def test_exact_boundary_is_explicit_unverified_and_grants_nothing(self):
        t=launch()
        for raw,hits in ((90000,(True,True,True)), (85000,(True,False,True)), (75000,(False,False,False))):
            completed=finish(t,raw,hits)
            self.assertIs(completed.result.result,rules.Result.EXACT_BOUNDARY_UNVERIFIED)
            self.assertFalse(rules.later_reception_ready(completed,rules.Context.GYM_RECEPTION))

    def test_24_exact_scoring_cases(self):
        count=0
        t=launch()
        for hits in product((False,True),repeat=len(GATES)):
            for effective,want in ((89_999,rules.Result.WITHIN),(90_000,rules.Result.EXACT_BOUNDARY_UNVERIFIED),
                                   (90_001,rules.Result.OVER)):
                actual=finish(t,effective-5000*hits.count(False),hits)
                self.assertEqual((actual.result.adjusted_ms,actual.result.result),(effective,want))
                count+=1
        self.assertEqual(count,24)

    def test_requires_correct_enrollment_mount_context_and_manifest(self):
        opts=dict(enrolled=True,ride="MIRAIDON",token="trial-two",gate_manifest=("opaque",))
        self.assertIsNotNone(rules.start(rules.Context.GYM_STARTER,**opts))
        for at in rules.Context:
            if at is not rules.Context.GYM_STARTER:
                self.assertIsNone(rules.start(at,**opts))
        for invalid in (dict(enrolled=1),dict(ride="MUDSDALE"),dict(token="  "),
                        dict(gate_manifest=()),dict(gate_manifest=("opaque","opaque"))):
            self.assertIsNone(rules.start(rules.Context.GYM_STARTER,**(opts|invalid)))

    def test_malformed_or_incomplete_report_and_context_do_not_score(self):
        t=launch()
        valid=report(t,42000,(True,True,True))
        for bad in (replace(valid,token="stale"),replace(valid,finish_crossed=False),
                    replace(valid,finish_crossed=1),replace(valid,elapsed_ms=float(42_000)),
                    replace(valid,elapsed_ms=-1),replace(valid,adjudicated_gates=valid.adjudicated_gates[:2]),
                    replace(valid,adjudicated_gates=valid.adjudicated_gates[::-1]),
                    replace(valid,adjudicated_gates=(valid.adjudicated_gates[0],)*3),
                    replace(valid,adjudicated_gates=(("fixture-n",1),*valid.adjudicated_gates[1:]))):
            self.assertIs(rules.finish(t,rules.Context.GYM_FINISH,bad),t)
        for at in rules.Context:
            if at is not rules.Context.GYM_FINISH:
                self.assertIs(rules.finish(t,at,valid),t)

    def test_no_replay_or_followup_on_track_only_later_reception(self):
        t=launch()
        early=report(t,32000,(True,True,True))
        f=rules.finish(t,rules.Context.GYM_FINISH,early)
        self.assertIs(rules.finish(f,rules.Context.GYM_FINISH,early),f)
        for at in rules.Context:
            self.assertEqual(rules.later_reception_ready(f,at),at is rules.Context.GYM_RECEPTION)
            self.assertFalse(rules.later_reception_ready(t,at))

    def test_detached_a10a_stays_unchanged(self):
        p=geometry.proof()
        self.assertEqual(p["geometry_sha256"],"266737511ee93ea576751d90d24fcd55041bb02e2ee2e5f0d86e993bff75b445")
        self.assertEqual(p["closed_caps"],3)
        self.assertEqual((p["map_allocations"],p["events"],p["transfers"]),(0,0,0))
        self.assertFalse(p["mount_available"] or p["timer_available"] or p["grusha_battle_available"])


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestTrial))
    if not result.wasSuccessful() or result.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A10B_GLASEADO_GYM_SCORE_SOURCE_OK "+json.dumps({
        "threshold_ms":rules.BUDGET_MS,"missed_gate_ms":rules.MISSED_GATE_MS,"exact_scoring_cases":24,
        "boundary_equality_unverified":True,"replay_separate":True,"runtime_binding":False,
        "battle_binding":False,"reward_binding":False,"clock_or_gate_detector":False,"map_allocations":0},sort_keys=True))
