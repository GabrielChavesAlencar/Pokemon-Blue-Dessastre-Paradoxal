"""A12b finite proof of the original order: 10 prompts, Emily, 15 prompts, Rafael."""
from dataclasses import replace
from itertools import permutations
import json
import unittest

import paldea_a12a_alfornada_plateau as exterior
import paldea_a12b_dendra_esp as k


def started():
    s=k.register(k.State(),k.Context.REGISTRATION)
    return k.accept_dendra(s,k.Context.DENDRA,ready=True)


def session(s,index):
    n=10 if index==1 else 15
    return k.record_session(s,k.Context.ESP_GYM,k.SessionReceipt(s.attempt,index,n,k.Outcome.PASSED))


def battle(s,enemy,outcome=k.Outcome.WIN):
    return k.record_trainer(s,k.Context.GYM_TRAINER,k.TrainerReceipt(s.attempt,enemy,outcome))


EVENTS=(lambda s:session(s,1),lambda s:battle(s,k.Trainer.EMILY),lambda s:session(s,2),
        lambda s:battle(s,k.Trainer.RAFAEL),lambda s:k.report_success(s,k.Context.RECEPTION))


def success(s=None):
    if s is None:
        s=started()
    for action in EVENTS:
        s=action(s)
    return s


class Alfornada(unittest.TestCase):
    def test_source_sessions_and_rosters(self):
        self.assertEqual(tuple((s.number,s.round_count) for s in k.SESSIONS),((1,10),(2,15)))
        self.assertEqual(k.ROSTERS[k.Trainer.EMILY],{"GOTHORITA","KIRLIA"})
        self.assertEqual(k.ROSTERS[k.Trainer.RAFAEL],{"GRUMPIG","INDEEDEE","MEDICHAM"})
        self.assertEqual(k.ORIGINAL_TRAINERS_LEVEL,43)

    def test_registration_then_acceptance(self):
        before=k.State()
        self.assertIs(k.accept_dendra(before,k.Context.DENDRA,ready=True),before)
        self.assertIs(k.register(before,k.Context.RECEPTION),before)
        registered=k.register(before,k.Context.REGISTRATION)
        self.assertIs(k.accept_dendra(registered,k.Context.DENDRA,ready=False),registered)
        self.assertIs(k.accept_dendra(registered,k.Context.DENDRA,ready=1),registered)
        self.assertIs(k.accept_dendra(registered,k.Context.REPLAY_STANDARD,ready=True),registered)
        self.assertIs(started().phase,k.Phase.FIRST_ESP)

    def test_exhaustive_five_transition_orderings(self):
        total=passes=0
        for order in permutations(range(5)):
            total+=1
            s=started()
            for index in order:
                s=EVENTS[index](s)
            if k.later_gym_handoff_ready(s,k.Context.RECEPTION):
                self.assertEqual(order,(0,1,2,3,4))
                passes+=1
        self.assertEqual((total,passes),(120,1))

    def test_wrong_counts_old_attempt_and_replay_dont_count(self):
        for p,num,qty in ((started(),1,10),(battle(session(started(),1),k.Trainer.EMILY),2,15)):
            good=k.SessionReceipt(p.attempt,num,qty,k.Outcome.PASSED)
            for r in (replace(good,attempt=0),replace(good,session_number=3-num),
                      replace(good,concluded_rounds=qty-1),replace(good,concluded_rounds=qty+1),
                      replace(good,outcome=k.Outcome.UNVERIFIED),replace(good,concluded_rounds=float(qty))):
                self.assertIs(k.record_session(p,k.Context.ESP_GYM,r),p)
            for at in (k.Context.REPLAY_STANDARD,k.Context.REPLAY_KNOCKOUT,k.Context.DENDRA):
                self.assertIs(k.record_session(p,at,good),p)

    def test_historical_battle_retry_keeps_trainer_checkpoint(self):
        emily=session(started(),1)
        rafael=session(battle(emily,k.Trainer.EMILY),2)
        for s,who,next_phase in ((emily,k.Trainer.EMILY,k.Phase.SECOND_ESP),
                                  (rafael,k.Trainer.RAFAEL,k.Phase.PASSED_AT_OBSERVATORY)):
            paused=battle(s,who,k.Outcome.LOSS)
            self.assertTrue(paused.waiting_battle_retry)
            self.assertIs(paused.phase,s.phase)
            self.assertIs(battle(paused,who),paused)
            self.assertIs(k.accept_dendra(paused,k.Context.DENDRA,ready=False),paused)
            retry=k.accept_dendra(paused,k.Context.DENDRA,ready=True)
            self.assertEqual((retry.phase,retry.attempt,retry.waiting_battle_retry),(s.phase,s.attempt+1,False))
            old=k.TrainerReceipt(s.attempt,who,k.Outcome.WIN)
            self.assertIs(k.record_trainer(retry,k.Context.GYM_TRAINER,old),retry)
            self.assertIs(battle(retry,who).phase,next_phase)

    def test_wrong_trainer_and_duplicate_receipt(self):
        emily=session(started(),1)
        other=battle(emily,k.Trainer.RAFAEL)
        self.assertIs(other,emily)
        old=k.TrainerReceipt(emily.attempt,k.Trainer.EMILY,k.Outcome.WIN)
        after=k.record_trainer(emily,k.Context.GYM_TRAINER,old)
        self.assertIsNot(after,emily)
        self.assertIs(k.record_trainer(after,k.Context.GYM_TRAINER,old),after)
        self.assertIs(k.record_trainer(emily,k.Context.RECEPTION,old),emily)

    def test_requires_actual_later_reception_not_training_area(self):
        s=started()
        for act in EVENTS[:4]:
            s=act(s)
        self.assertIs(s.phase,k.Phase.PASSED_AT_OBSERVATORY)
        self.assertFalse(k.later_gym_handoff_ready(s,k.Context.RECEPTION))
        self.assertIs(k.report_success(s,k.Context.DENDRA),s)
        a=k.report_success(s,k.Context.RECEPTION)
        self.assertTrue(k.later_gym_handoff_ready(a,k.Context.RECEPTION))
        self.assertFalse(k.later_gym_handoff_ready(a,k.Context.ESP_GYM))
        self.assertIs(k.report_success(a,k.Context.RECEPTION),a)

    def test_no_scope_drift(self):
        p=exterior.proof()
        self.assertEqual(p["geometry_sha256"],"c7fd851dc5ed20bbf7f851063f9030e65cde3c9f0ab9e2b8ffce5b5fb70e1c80")
        self.assertEqual((p["map_allocations"],p["events"],p["transfers"]),(0,0,0))
        self.assertFalse(p["tulip_available"] or p["esp_available"])
        with self.assertRaises(ValueError):
            k.State(k.Phase.FIRST_ESP,1,True)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Alfornada))
    if not result.wasSuccessful() or result.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A12B_DENDRA_ESP_GATE_OK "+json.dumps({
        "session_rounds":[10,15],"trainer_order":["emily","rafael"],"level_reference":43,
        "stage_orders_checked":120,"valid_orders":1,"battle_retry_checkpoint":True,
        "later_reception_required":True,"timing_policy_bound":False,"battle_binding":False,
        "runtime_binding":False,"events":0,"map_allocations":0},sort_keys=True))
