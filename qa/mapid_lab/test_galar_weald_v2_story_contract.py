import os
from dataclasses import replace
from pathlib import Path
import unittest
from galar_weald_v2_story_contract import *

A=Slot(73,503)
B=Slot(73,504)
C=Slot(99,503)
START=State(A)
chase=Observation(A,"wooloo_chase",POST_GATE,("WOOLOO","HOP","entry_opened"))
entry=Transfer(A,ENTER,POST_GATE,FOREST_GATE)
outside=Transfer(A,EXIT,FOREST_GATE,POST_GATE)
forced=Transfer(A,RESCUE_EXIT,FOG_ANCHOR,POST_GATE)

def at(i,p=(),slot=A):
    name,(x,y),_=BEATS[i]
    return Observation(slot,name,(WEALD,x,y),p)

def initial():
    return traverse(begin_chase(START,HopCompletion(A,1,True),chase),entry)

def until_fog():
    s=initial()
    for i in range(FOG_I):
        species=BEATS[i][2]
        s=finish_encounter(s,at(i,(*species,Outcome.WIN))) if species else cue(s,at(i))
    assert s.beats==FOG_I
    return s

def returned():
    s=until_fog()
    scene=start_fog(s,at(FOG_I))
    for _ in range(3):scene,_=fog_input(scene,"fight")
    s=finish_fog(s,at(FOG_I,("faded_after_three_turns",)),scene)
    s=rescue(s,at(7,("LEON","WOOLOO","safe")))
    return traverse(s,forced)

def restore(s):
    # Exercises checkpoint values, not a live RPG Maker save.
    return replace(s,slot=Slot(s.slot.owner,s.slot.starter))

class FakeLedger:
    """Test of the required atomic runtime boundary, never a game bag/save."""
    def __init__(self,s,count=0):
        self.current=(s,count,frozenset())
    def commit(self,d,room=True,fail=False):
        s,count,keys=self.current
        if d.before!=s or d.idempotency in keys or not room or fail:
            return False
        self.current=(d.after,count+d.reward[1],keys|{d.idempotency})
        return True

class Story(unittest.TestCase):
    def test_chase_uses_same_slot_and_hop_completion_not_win_only(self):
        for decision in (1,2,5):
            self.assertTrue(begin_chase(START,HopCompletion(A,decision,True),chase).chase)
        for bad in (HopCompletion(A,0,True),HopCompletion(A,False,True),HopCompletion(A,2,False),
                    HopCompletion(B,2,True),HopCompletion(C,1,True),HopCompletion(A,1,True,"unknown")):
            self.assertIs(begin_chase(START,bad,chase),START)
        self.assertIs(begin_chase(START,HopCompletion(A,1,True),replace(chase,payload=("HOP",))),START)
        self.assertIs(traverse(START,entry),START)

    def test_entry_requires_exact_event_direction_and_endpoints(self):
        s=begin_chase(START,HopCompletion(A,2,True),chase)
        for t in (replace(entry,event="script_teleport"),replace(entry,arrival=(7022,33,17)),
                  replace(entry,departure=(7000,0,30)),replace(entry,slot=B),forced):
            self.assertIs(traverse(s,t),s)
        self.assertTrue(traverse(s,entry).in_forest)

    def test_encounters_order_species_level_and_regular_flee(self):
        s=initial()
        self.assertEqual(encounter(s,at(0)),("SKWOVET",2))
        self.assertIsNone(encounter(s,at(2)))
        self.assertIsNone(encounter(s,at(0,slot=B)))
        for outcome in (Outcome.LOSS,Outcome.CAPTURED,Outcome.INTERRUPTED,"win"):
            self.assertIs(finish_encounter(s,at(0,("SKWOVET",2,outcome))),s)
        self.assertIs(finish_encounter(s,at(0,("SKWOVET",3,Outcome.WIN))),s)
        w=finish_encounter(s,at(0,("SKWOVET",2,Outcome.FLED)))
        self.assertEqual(w.beats,1)
        self.assertIs(finish_encounter(w,at(0,("SKWOVET",2,Outcome.WIN))),w)
        self.assertIs(finish_encounter(w,at(2,("ROOKIDEE",2,Outcome.WIN))),w)
        self.assertEqual(until_fog().beats,6)

    def test_voluntary_exit_and_retry_after_real_loss(self):
        s=finish_encounter(initial(),at(0,("SKWOVET",2,Outcome.WIN)))
        p=restore(traverse(s,outside))
        self.assertEqual(p.beats,1)
        self.assertFalse(p.in_forest)
        self.assertIsNone(return_receipt(p,A))
        self.assertEqual(traverse(p,entry),s)
        s=cue(s,at(1))
        loss=at(2,("ROOKIDEE",2,Outcome.LOSS))
        t=Transfer(A,"GALAR_WEALD_BLACKOUT_RECOVERY",loss.at,POST_GATE)
        self.assertIs(recover_after_blackout(s,loss,replace(t,arrival=(9999,1,1))),s)
        self.assertIs(recover_after_blackout(s,loss,replace(t,slot=B)),s)
        p=recover_after_blackout(s,loss,t)
        self.assertFalse(p.in_forest)
        self.assertIsNone(return_receipt(p,A))
        self.assertEqual(encounter(traverse(restore(p),entry),at(2)),("ROOKIDEE",2))

    def test_fog_is_three_futile_fight_turns_and_leaks_no_capture(self):
        s=until_fog()
        self.assertIsNone(start_fog(initial(),at(6)))
        self.assertIsNone(start_fog(s,at(6,slot=C)))
        scene=start_fog(s,at(6))
        for a in ("run","capture","bag","choose_ZACIAN","choose_ZAMAZENTA"):
            u,label=fog_input(scene,a)
            self.assertIs(u,scene)
            self.assertIn("denied_no_turn",label)
        for n in range(1,4):
            scene,which=fog_input(scene,"fight")
            self.assertEqual(scene.turns,n)
            self.assertEqual(which,"attack_ineffective" if n<3 else "faded_after_three_turns")
            self.assertFalse(scene.damage or scene.captures or scene.escaped or scene.chosen_legendary)
        evidence=at(6,("faded_after_three_turns",))
        self.assertIs(finish_fog(s,evidence,replace(scene,turns=2)),s)
        self.assertIs(finish_fog(s,evidence,replace(scene,chosen_legendary=True)),s)
        self.assertIs(finish_fog(s,evidence,replace(scene,damage=1)),s)
        self.assertIs(finish_fog(s,evidence,replace(scene,escaped=True)),s)
        self.assertIs(finish_fog(s,evidence,replace(scene,captures=1)),s)
        self.assertIs(finish_fog(s,evidence,replace(scene,slot=B)),s)
        self.assertEqual(finish_fog(s,evidence,scene).beats,7)
        self.assertEqual(fog_input(scene,"fight"),(scene,"scene_finished"))

    def test_only_leon_rescue_transfer_can_yield_shared_receipt(self):
        before=until_fog()
        self.assertIs(traverse(before,forced),before)
        self.assertIs(rescue(before,at(7,("LEON","WOOLOO","safe"))),before)
        fog_done=finish_fog(before,at(6,("faded_after_three_turns",)),FogScene(A,3))
        self.assertIs(rescue(fog_done,at(7,("LEON","DUBWOOL","safe"))),fog_done)
        late=rescue(fog_done,at(7,("LEON","WOOLOO","safe")))
        self.assertIsNone(return_receipt(traverse(late,outside),A))
        self.assertIs(traverse(late,replace(forced,event=EXIT)),late)
        self.assertIs(traverse(late,replace(forced,slot=B)),late)
        r=restore(traverse(late,forced))
        self.assertEqual(return_receipt(r,A),
            {"schema":1,"milestone":"galar.story.initial-weald-return.v1","owner_id":73,"starter_personal_id":503})
        self.assertIsNone(return_receipt(r,B))
        self.assertIsNone(return_receipt(r,C))
        self.assertIs(traverse(r,forced),r)
        self.assertIsNone(capture_setup(r,A))

    def test_mom_reward_failed_capacity_or_commit_retry_and_stale_delivery(self):
        s=returned()
        o=Observation(A,"mom_farewell",(HOME,1,1),("MOM","binding_verified"))
        self.assertIsNone(mom_claim(initial(),o))
        self.assertIsNone(mom_claim(s,replace(o,slot=B)))
        self.assertIsNone(mom_claim(s,replace(o,at=POST_GATE)))
        self.assertIsNone(mom_claim(s,replace(o,payload=("MOM",))))
        d=mom_claim(s,o)
        self.assertEqual(d.reward,("POKEBALL",5))
        ledger=FakeLedger(s,2)
        self.assertFalse(ledger.commit(d,room=False))
        self.assertFalse(ledger.commit(d,fail=True))
        self.assertEqual(ledger.current[:2],(s,2))
        self.assertIsNone(capture_setup(ledger.current[0],A))
        self.assertTrue(ledger.commit(d))
        self.assertEqual(ledger.current[1],7)
        self.assertFalse(ledger.commit(d))
        saved=restore(ledger.current[0])
        self.assertIsNone(mom_claim(saved,o))
        self.assertIsNone(capture_setup(saved,B))
        self.assertEqual(capture_setup(saved,A)["milestone"],"galar.story.post-weald-mom-balls.v1")
        self.assertEqual(return_receipt(saved,A),return_receipt(s,A))

    def test_checkpoint_rejects_impossible_order(self):
        for kwargs in ({"mom_claimed":True},{"returned":True},{"beats":5},{"in_forest":True},{"beats":True}):
            with self.assertRaises(ValueError): State(A,**kwargs)

    @unittest.skipUnless(os.getenv("GALAR_WEALD_ART"),"requires the pinned approved PNG and JSON")
    def test_all_candidate_contacts_on_verified_early_dry_geometry(self):
        import galar_weald_v2_stage as stage
        ref=stage.exact_inputs(Path(os.environ["GALAR_WEALD_ART"]))
        _, reachable,grass=stage.early_topology(ref)
        candidates=[p for _,p,_ in BEATS]
        self.assertTrue(all(p in reachable and p not in grass for p in candidates))
        walked=0
        prev=stage.WEALD_STAND
        for point in candidates:
            walked+=stage.distances(prev,reachable)[point]
            prev=point
        self.assertGreaterEqual(walked,96)
        self.assertFalse(any(y<26 for x,y in reachable))
        self.assertEqual(len(grass),133)

if __name__=="__main__":
    unittest.main()
