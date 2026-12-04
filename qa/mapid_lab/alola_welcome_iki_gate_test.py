from dataclasses import replace
import unittest
from alola_bridge_rescue_rule import (Rescue,Refused,Prerequisite,Witness,Member,Spearow,
    BattleEnd,SITE,STONE,BATTLE_KEY,HAU_KEY)
from alola_welcome_iki_gate import ThanksAtIki,Cue,Records,Bag,IKI

class TestIkiPostRescue(unittest.TestCase):
    def setUp(self):
        self.c,self.player,self.rs,self.actor,self.storage,self.opening,self.battle=[object() for _ in range(7)]
        self.r=Rescue(self.c,self.opening,self.rs,self.battle,self.storage)
        self.state=self.welcome_state()
        self.d,self.p=object(),object()
        self.bare=Records(self.storage,self.c,self.player,None,None)
        self.both=replace(self.bare,pokedex=self.d,passport=self.p)
        self.before=Bag(self.storage,self.c,self.player,(("POTION",2),(STONE,1)))
        self.after=replace(self.before,entries=(("POTION",2),))

    def welcome_state(self):
        return ThanksAtIki(self.c,self.player,self.rs,self.actor,self.storage)

    def mark(self,actor,action,site=IKI):
        return Cue(self.actor,self.c,site,actor,action)

    def rescue_to_iki(self):
        w=lambda k,a,scene=SITE: Witness(self.rs,self.c,scene,k,a)
        self.r.opening(Prerequisite(self.c,self.opening,"ULTRA_MOON",HAU_KEY,"win"))
        same=object()
        self.r.assist(w("heal_before_spearow","LILLIE"),(Member(same,1,20),),(Member(same,20,20),))
        bird=Spearow("SPEAROW",4,"KEENEYE",("LEER","PURSUIT"),None,False,"male")
        encounter=object()
        self.r.ambush(w("spearow_at_threshold","SPEAROW"),battle=encounter,issuer=self.battle,key=BATTLE_KEY,foe=bird)
        self.r.battle_end(BattleEnd(self.battle,encounter,bird,"won","win",True))
        for signal,actor in (("first_bridge_shake","BRIDGE"),("second_bridge_shake","BRIDGE"),
           ("third_bridge_shake","BRIDGE"),("shield_nebby","PLAYER"),("break_bridge","NEBBY"),
           ("rescue_player_and_nebby","TAPU_KOKO")):
            self.r.sequence(w(signal,actor))
        self.r.sparkling_stone(w("hand_off_sparkling_stone","LILLIE"),issuer=self.storage,before={},after={STONE:1})
        self.r.followup(w("lillie_recounts_rescue_to_hala","LILLIE",IKI))

    def welcome(self):
        self.rescue_to_iki()
        self.state.welcome(self.r,self.mark("KUKUI","welcomes_after_nebby_rescue"))

    def records(self):
        self.welcome()
        self.state.records(self.mark("KUKUI","pokedex_and_trainer_passport"),self.bare,self.both)

    def test_owned_welcome_to_invitation_without_stone_duplication(self):
        self.records()
        loan=self.mark("HALA","borrows_this_sparkling_stone")
        self.state.loan(loan,self.r,self.before,self.after)
        with self.assertRaises(Refused): self.state.loan(loan,self.r,self.before,self.after)
        self.state.invite(self.mark("HALA","invites_to_next_story_day_festival"))
        self.assertEqual(self.state.stage,"festival_invited")
        self.assertEqual(self.r.bridge_state,"collapsed")
        with self.assertRaises(Refused): self.state.invite(self.mark("HALA","invites_to_next_story_day_festival"))

    def test_reject_incomplete_wrong_source_and_replayed_rescue(self):
        cue=self.mark("KUKUI","welcomes_after_nebby_rescue")
        with self.assertRaises(Refused): self.state.welcome(self.r,cue)
        self.rescue_to_iki()
        for c in (replace(cue,authority=object()),replace(cue,site=SITE),
                  replace(cue,campaign=object()),replace(cue,actor="HALA")):
            with self.assertRaises(Refused): self.state.welcome(self.r,c)
        with self.assertRaises(Refused): self.state.welcome(object(),cue)
        self.state.welcome(self.r,cue)
        with self.assertRaises(Refused): self.welcome_state().welcome(self.r,cue)

    def test_preserve_foreign_journey_records_without_copy_or_fake_passport(self):
        self.welcome()
        cue=self.mark("KUKUI","pokedex_and_trainer_passport")
        previously=replace(self.bare,pokedex=self.d)
        for after in (replace(self.both,pokedex=object()),replace(self.both,passport=None),
                      replace(self.both,passport=self.d),replace(self.both,player=object())):
            with self.assertRaises(Refused): self.state.records(cue,previously,after)
        self.state.records(cue,previously,self.both)
        with self.assertRaises(Refused): self.state.records(cue,previously,self.both)

    def test_cannot_invite_without_loan_or_remove_other_items(self):
        self.records()
        loan=self.mark("HALA","borrows_this_sparkling_stone")
        with self.assertRaises(Refused): self.state.invite(self.mark("HALA","invites_to_next_story_day_festival"))
        with self.assertRaises(Refused): self.state.loan(loan,object(),self.before,self.after)
        for before,after in ((self.before,self.before),
                             (replace(self.before,entries=(("POTION",2),(STONE,2))),self.after),
                             (self.before,replace(self.after,entries=())),(self.before,replace(self.after,authority=object()))):
            with self.assertRaises(Refused): self.state.loan(loan,self.r,before,after)

if __name__=="__main__": unittest.main()
