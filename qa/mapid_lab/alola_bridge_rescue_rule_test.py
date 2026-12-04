from dataclasses import replace
import unittest
from alola_bridge_rescue_rule import (Rescue,Refused,Prerequisite,Witness,Member,Spearow,
    BattleEnd,SITE,FOLLOWUP,STONE,BATTLE_KEY,HAU_KEY)

class TestBridgeRescueSources(unittest.TestCase):
    def setUp(self):
        self.c,self.o,self.s,self.b,self.i=(object() for _ in range(5))
        self.r=Rescue(self.c,self.o,self.s,self.b,self.i)
        self.foe=Spearow("SPEAROW",4,"KEENEYE",("LEER","PURSUIT"),None,False,"female")
        self.fight=object()
        self.party=(Member(object(),1,20),)
        self.healed=(replace(self.party[0],hp=20),)
    def mark(self,event,actor,scene=SITE):
        return Witness(self.s,self.c,scene,event,actor)
    def start(self):
        self.r.opening(Prerequisite(self.c,self.o,"ULTRA_SUN",HAU_KEY,"loss"))
        self.r.assist(self.mark("heal_before_spearow","LILLIE"),self.party,self.healed)
    def ambush(self,**edits):
        args={"battle":self.fight,"issuer":self.b,"key":BATTLE_KEY,"foe":self.foe}
        args.update(edits)
        self.r.ambush(self.mark("spearow_at_threshold","SPEAROW"),**args)
    def victory(self):
        self.start()
        self.ambush()
        self.r.battle_end(BattleEnd(self.b,self.fight,self.foe,"won","win",True))
    def sequence(self):
        for kind,actor in (("first_bridge_shake","BRIDGE"),("second_bridge_shake","BRIDGE"),
                           ("third_bridge_shake","BRIDGE"),("shield_nebby","PLAYER"),
                           ("break_bridge","NEBBY"),("rescue_player_and_nebby","TAPU_KOKO")):
            self.r.sequence(self.mark(kind,actor))
    def test_actual_order_keeps_bridge_broken_after_iki_handoff(self):
        self.victory()
        self.assertEqual(self.r.bridge_state,"unstable")
        self.sequence()
        self.assertEqual(self.r.bridge_state,"collapsed")
        before={"POTION":1}
        sender=self.mark("hand_off_sparkling_stone","LILLIE")
        self.r.sparkling_stone(sender,issuer=self.i,before=before,after={**before,STONE:1})
        with self.assertRaises(Refused):
            self.r.sparkling_stone(sender,issuer=self.i,before=before,after={**before,STONE:1})
        self.r.followup(self.mark("lillie_recounts_rescue_to_hala","LILLIE",FOLLOWUP))
        self.assertEqual((self.r.stage,self.r.bridge_state),("iki_handoff","collapsed"))
    def test_engagement_is_not_the_sm_scene_or_wrong_healing_owner(self):
        for p in (Prerequisite(self.c,self.o,"SUN",HAU_KEY,"win"),
                  Prerequisite(self.c,self.o,"ULTRA_MOON",HAU_KEY,"capture"),
                  Prerequisite(self.c,object(),"ULTRA_MOON",HAU_KEY,"win")):
            with self.assertRaises(Refused): self.r.opening(p)
        self.r.opening(Prerequisite(self.c,self.o,"ULTRA_MOON",HAU_KEY,"win"))
        w=self.mark("heal_before_spearow","LILLIE")
        for actor,party in ((replace(w,actor="KUKUI"), self.healed), (w,self.party),
                            (w,(replace(self.healed[0],ref=object()),))):
            with self.assertRaises(Refused): self.r.assist(actor,self.party,party)
        self.r.assist(w,self.party,self.healed)
        self.assertEqual(self.r.stage,"prehealed")
    def test_noncanonical_bird_and_cross_battle_witness_refused(self):
        self.start()
        for foe in (replace(self.foe,level=7), replace(self.foe,shiny=True),
                    replace(self.foe,moves=("PECK",)),replace(self.foe,held_item="POTION")):
            with self.assertRaises(Refused): self.ambush(foe=foe)
        self.ambush()
        with self.assertRaises(Refused):
            self.r.battle_end(BattleEnd(self.b,object(),self.foe,"won","win",True))
        with self.assertRaises(Refused):
            self.r.battle_end(BattleEnd(self.b,self.fight,replace(self.foe),"won","win",True))
        self.assertEqual(self.r.stage,"fight")
    def test_caught_fled_loss_and_fake_win_advance_nothing(self):
        for outcome,decision,hp in (("caught","capture",False),("fled","run",False),("lost","loss",False),
                                    ("unknown","unresolved",False),("won","win",False)):
            with self.subTest(outcome=outcome):
                self.setUp()
                self.start()
                self.ambush()
                result=BattleEnd(self.b,self.fight,self.foe,outcome,decision,hp)
                self.r.battle_end(result)
                self.assertEqual((self.r.stage,self.r.bridge_state),("unresolved_outcome","unstable"))
                with self.assertRaises(Refused): self.r.battle_end(result)
                with self.assertRaises(Refused): self.r.sequence(self.mark("first_bridge_shake","BRIDGE"))
    def test_skip_jolt_wrong_rescuer_duplicate_stone_or_wrong_followup_rejected(self):
        self.victory()
        with self.assertRaises(Refused): self.r.sequence(self.mark("shield_nebby","PLAYER"))
        self.r.sequence(self.mark("first_bridge_shake","BRIDGE"))
        with self.assertRaises(Refused): self.r.sequence(self.mark("first_bridge_shake","BRIDGE"))
        for x in ("second_bridge_shake","third_bridge_shake"):
            self.r.sequence(self.mark(x,"BRIDGE"))
        self.r.sequence(self.mark("shield_nebby","PLAYER"))
        self.r.sequence(self.mark("break_bridge","NEBBY"))
        with self.assertRaises(Refused): self.r.sequence(self.mark("rescue_player_and_nebby","LILLIE"))
        self.r.sequence(self.mark("rescue_player_and_nebby","TAPU_KOKO"))
        w=self.mark("hand_off_sparkling_stone","LILLIE")
        for a in ({STONE:2},{STONE:1,"POTION":1},{}):
            with self.assertRaises(Refused): self.r.sparkling_stone(w,issuer=self.i,before={},after=a)
        self.r.sparkling_stone(w,issuer=self.i,before={},after={STONE:1})
        with self.assertRaises(Refused): self.r.followup(self.mark("lillie_recounts_rescue_to_hala","LILLIE"))

if __name__=="__main__":
    unittest.main()
