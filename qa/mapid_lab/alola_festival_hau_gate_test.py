from dataclasses import replace
from pathlib import Path
import ast
import unittest

from alola_bridge_rescue_rule import Member,Refused
from alola_welcome_iki_gate import Cue,IKI
import alola_welcome_iki_gate_test as iki_helpers
from alola_festival_hau_gate import (Festival,Day,EarlyChoice,KEY,EXPECTED_TYPE,
    SCENE_WITNESS,AssetReceipt,ASSET_REVISION,HAU_ASSETS,PARTNER,PICHU,
    HISTORICAL_STORY_DAY,BattleEnd,RING)


class TestFestivalWitness(unittest.TestCase):
    def setUp(self):
        self.pre=iki_helpers.TestIkiPostRescue()
        self.pre.setUp()
        self.day,self.starter,self.battle_author,self.art=object(),object(),object(),object()
        self.p=self.new_festival()
        self.story=Day(self.day,self.pre.c,0,1,HISTORICAL_STORY_DAY)
        self.choice=EarlyChoice(self.starter,self.pre.c,self.pre.player,"ROWLET")
        self.open=self.pre.mark("KUKUI","opens_first_melemele_festival")
        self.verified=AssetReceipt(self.art,ASSET_REVISION,HAU_ASSETS)
        self.battle=object()

    def new_festival(self):
        return Festival(self.pre.c,self.pre.player,self.pre.actor,self.day,self.starter,self.battle_author,self.art)

    def invite(self):
        self.pre.records()
        self.pre.state.loan(self.pre.mark("HALA","borrows_this_sparkling_stone"),
                            self.pre.r,self.pre.before,self.pre.after)
        self.pre.state.invite(self.pre.mark("HALA","invites_to_next_story_day_festival"))

    def arrive(self):
        self.invite()
        self.p.arrive(self.pre.state,self.story,self.choice,self.open)

    def heal(self):
        ref=object()
        self.p.hala_heals(self.pre.mark("HALA","heals_before_hau_festival"),(Member(ref,4,20),),(Member(ref,20,20),))

    def fight(self,**edits):
        self.roster=(PICHU,PARTNER[self.choice.choice])
        opts={"issuer":self.battle_author,"key":KEY,"battle":self.battle,
              "trainer_type":EXPECTED_TYPE,"roster":self.roster}
        opts.update(edits)
        self.p.battle(self.pre.mark("HAU",SCENE_WITNESS),self.verified,**opts)

    def won(self,**edits):
        w=BattleEnd(self.battle_author,self.battle,"win","win","win",self.roster)
        self.p.terminal(replace(w,**edits) if edits else w)

    def test_exact_authentic_roster_in_each_starter_path_and_one_ring(self):
        for chosen,foe in (("ROWLET","POPPLIO"),("LITTEN","ROWLET"),("POPPLIO","LITTEN")):
            with self.subTest(chosen=chosen):
                self.setUp()
                self.choice=replace(self.choice,choice=chosen)
                self.arrive()
                self.heal()
                self.fight()
                self.assertEqual([(x.species,x.level) for x in self.roster],[("PICHU",6),(foe,7)])
                self.won()
                self.p.approval(self.pre.mark("TAPU_KOKO","heard_after_festival_win"))
                cue=self.pre.mark("HALA","crafted_ring_from_borrowed_stone")
                with self.assertRaises(Refused): self.p.ring(cue,"Z_RING",had=False,has=True)
                self.p.ring(cue,RING,had=False,has=True)
                with self.assertRaises(Refused): self.p.ring(cue,RING,had=False,has=True)
                self.assertEqual(self.p.stage,"ceremony_completed")

    def test_only_next_narrative_day_and_original_same_player_start_invite(self):
        with self.assertRaises(Refused): self.p.arrive(self.pre.state,self.story,self.choice,self.open)
        self.invite()
        for d in (replace(self.story,day_now=0),replace(self.story,day_now=2),
                  replace(self.story,campaign=object()),replace(self.story,witnessed="wall_clock_only")):
            with self.assertRaises(Refused): self.p.arrive(self.pre.state,d,self.choice,self.open)
        with self.assertRaises(Refused):
            self.p.arrive(self.pre.state,self.story,replace(self.choice,player=object()),self.open)
        self.p.arrive(self.pre.state,self.story,self.choice,self.open)
        with self.assertRaises(Refused): self.new_festival().arrive(self.pre.state,self.story,self.choice,self.open)

    def test_refuse_old_rival_roster_replace_actors_markers_or_scaled_team(self):
        self.arrive()
        with self.assertRaises(Refused): self.fight()
        self.heal()
        for edits in ({"key":"alola:usum:route_01:first_hau"},
                      {"roster":(replace(PARTNER["ROWLET"],level=5),)},
                      {"roster":(replace(PICHU,level=40),PARTNER["ROWLET"])},
                      {"trainer_type":"ALOLA_GENERIC_TRAINER"}):
            with self.assertRaises(Refused): self.fight(**edits)
        locked=self.verified
        self.verified=replace(locked,roles=())
        with self.assertRaises(Refused): self.fight()
        self.verified=locked
        self.fight()
        with self.assertRaises(Refused): self.won(battle=object())

    def test_losses_unowned_defeats_or_inconsistent_graphical_results_end_unresolved(self):
        for edits in ({"decision":"loss","graphical":"loss","after_battle":"loss","defeated":()},
                      {"graphical":"loss"},{"defeated":(PICHU,)},{"defeated":(replace(PICHU),PARTNER["ROWLET"])}):
            with self.subTest(edits=edits):
                self.setUp()
                self.arrive()
                self.heal()
                self.fight()
                self.won(**edits)
                self.assertEqual(self.p.stage,"unresolved_festival_outcome")
                with self.assertRaises(Refused): self.p.approval(self.pre.mark("TAPU_KOKO","heard_after_festival_win"))

    def test_source_uses_previously_verified_stock_assets_not_a_synthetic_actor(self):
        rows=ast.parse((Path(__file__).parent/"alola_hau_seed.py").read_text(encoding="utf8")).body
        constants={}
        for row in rows:
            if isinstance(row,ast.Assign) and len(row.targets)==1 and isinstance(row.targets[0],ast.Name):
                if row.targets[0].id in ("COMMIT","ROLES"):
                    constants[row.targets[0].id]=ast.literal_eval(row.value)
        self.assertEqual(constants["COMMIT"],ASSET_REVISION)
        self.assertEqual(tuple(constants["ROLES"][tag] for tag in ("walking","battle")),HAU_ASSETS)

if __name__=="__main__": unittest.main()
