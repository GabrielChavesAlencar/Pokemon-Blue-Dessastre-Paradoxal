"""Dry controls tested without running an engine or saving anything."""
from copy import deepcopy
import unittest

import alola_hau_seed as h
import alola_hau01_gate as g


class SeedTest(unittest.TestCase):
    def setUp(self):
        fresh=g.start_qa("qa-session0001","ULTRA_MOON","ROWLET")
        self.t=g.choose(fresh,accepted=True,nonce="qa-nonce000001",map_id=6010,pos=(7,5))
        self.owner=(h.TYPE,h.TRAINER,0,g.PINNED["ROWLET"],6010,2)
        self.obj=object()

    def witness(self):
        return h.begin_sheet(self.t,self.obj,self.owner,live_battle_hook=True,can_lose=True)

    def test_exact_placement_reserves_distinct_slot(self):
        c=h.config()
        self.assertTrue(h.verify_gate_and_placement(c))
        self.assertTrue(h.verify_gate_and_placement(c,{1}))
        with self.assertRaisesRegex(ValueError,"occupied"):
            h.verify_gate_and_placement(c,{2})
        with self.assertRaisesRegex(ValueError,"foreign"):
            h.verify_gate_and_placement(c,{9})
        wrong=deepcopy(c)
        wrong["placement"]={"actor_slot":2}
        with self.assertRaisesRegex(ValueError,"placement scope"):
            h.verify_gate_and_placement(wrong)

    def test_no_unpinned_or_blank_sprite(self):
        with self.assertRaisesRegex(ValueError,"unverified"):
            h.verify_stock({})
        with self.assertRaisesRegex(ValueError,"unverified"):
            h.verify_stock({h.ROLES["walking"][0]:b"trainer.png"})

    def test_actual_witness_sequence_supports_win_and_loss_fixture(self):
        for code,result in ((1,"win"),(2,"loss")):
            w=h.observe_end(self.witness(),self.obj,code,can_lose=True)
            self.assertIs(self.t,h.adjudicate(self.t,w))
            w=h.observe_core_return(w,self.obj,code)
            after=h.adjudicate(self.t,w)
            self.assertEqual(after.outcome,result)
            self.assertFalse(after.map_materialized)
            self.assertFalse(after.grants_badge)
            self.assertIs(after,h.adjudicate(after,w))

    def test_raw_boolean_or_skip_cannot_open(self):
        skip=h.observe_core_return(self.witness(),self.obj,1)
        self.assertIs(self.t,h.adjudicate(self.t,skip))
        w=h.observe_end(self.witness(),self.obj,True,can_lose=True)
        self.assertIs(self.t,h.adjudicate(self.t,h.observe_core_return(w,self.obj,1)))
        w=h.observe_end(self.witness(),self.obj,2,can_lose=True)
        self.assertIs(self.t,h.adjudicate(self.t,h.observe_core_return(w,self.obj,False)))

    def test_conflicting_and_different_battle_witness_fail_closed(self):
        w=h.observe_end(self.witness(),object(),2,can_lose=True)
        self.assertIs(self.t,h.adjudicate(self.t,h.observe_core_return(w,self.obj,2)))
        w=h.observe_end(self.witness(),self.obj,1,can_lose=True)
        self.assertIs(self.t,h.adjudicate(self.t,h.observe_core_return(w,self.obj,2)))
        repeat=h.observe_end(w,self.obj,1,can_lose=True)
        self.assertIs(self.t,h.adjudicate(self.t,h.observe_core_return(repeat,self.obj,1)))

    def test_outcome_cant_use_wrong_trainer_or_lose_blackout(self):
        bogus=(h.TYPE,"Hau (1v1)",0,g.PINNED["ROWLET"],6010,2)
        with self.assertRaisesRegex(ValueError,"identity"):
            h.begin_sheet(self.t,self.obj,bogus,live_battle_hook=True,can_lose=True)
        with self.assertRaisesRegex(ValueError,"loss"):
            h.begin_sheet(self.t,self.obj,self.owner,live_battle_hook=True,can_lose=False)
        for code in (0,3,4,5):
            w=h.observe_core_return(h.observe_end(self.witness(),self.obj,code,can_lose=True),self.obj,code)
            self.assertIs(self.t,h.adjudicate(self.t,w))


if __name__=="__main__":
    unittest.main()
