import unittest
from dataclasses import replace
from alola_paired_legendary_gate import (Gate, Refused, Visit, Target, Storage, Terminal,
    StoryReceipt, TitleReceipt, BRIDGE, POINT, PAIR, PINNED_WINDOW, ELITE_FOUR)


class TestPairGate(unittest.TestCase):
    def setUp(self):
        self.c, self.story, self.title, self.move, self.battle, self.storage = (object() for _ in range(6))
        self.g = Gate(self.c, story_author=self.story, title_author=self.title,
                      movement_author=self.move, battle_author=self.battle, storage_author=self.storage)
        self.starter = Target("ROWLET", 50, "owned-original")
        self.base = Storage(self.storage,self.c,(self.starter,),())
        self.w = StoryReceipt(self.story,self.c,PINNED_WINDOW,True)
        self.t = TitleReceipt(self.title,self.c,"ALOLA",1,ELITE_FOUR,"HAU",True)

    def visit(self,n):
        visit=Visit(self.move,self.c,BRIDGE,POINT,n)
        self.g.visit(visit)
        return visit

    def begin(self,v,s,uid,storage=None):
        t,b=Target(s,60,uid),object()
        self.g.start(v,actor=self.battle,battle=b,target=t,before=storage or self.base)
        return t,Terminal(self.battle,v,b,t,"caught")

    def test_both_sequences_same_point_order_and_no_third(self):
        for first,second in PAIR.items():
            with self.subTest(first=first):
                self.setUp()
                v=self.visit(1)
                self.g.story_window(self.w)
                self.g.choose(v,first)
                t,res=self.begin(v,first,"capture-a")
                saved=replace(self.base,pc=(t,))
                self.g.terminal(res,saved)
                self.g.local_title(self.t)
                self.assertEqual(self.g.offers(v),())
                self.g.leave(v,self.move)
                v2=self.visit(2)
                self.assertEqual(self.g.offers(v2),(second,))
                t2,res2=self.begin(v2,second,"capture-b",saved)
                self.g.terminal(res2,replace(saved,party=(self.starter,t2)))
                self.g.leave(v2,self.move)
                self.assertEqual(self.g.offers(self.visit(3)),())
                self.assertEqual(self.g.captures,(first,second))

    def test_late_first_visit_after_title_still_allows_both_choices(self):
        self.g.story_window(self.w)
        self.g.local_title(self.t)
        v=self.visit(1)
        self.assertEqual(self.g.offers(v),tuple(PAIR))
        self.g.choose(v,None)
        self.assertEqual(self.g.offers(v),tuple(PAIR))
        self.g.choose(v,"LUNALA")
        self.assertEqual(self.g.offers(v),("LUNALA",))
        with self.assertRaises(Refused):
            self.g.choose(v,"SOLGALEO")

    def test_wrong_source_window_site_or_league_never_count(self):
        v=self.visit(1)
        with self.assertRaises(Refused): self.g.story_window(replace(self.w,key="ALOLA_Mina_candidate"))
        with self.assertRaises(Refused): self.g.local_title(replace(self.t,region="KANTO"))
        self.assertEqual(self.g.offers(v),())
        self.g.story_window(self.w)
        self.g.choose(v,"SOLGALEO")
        t,res=self.begin(v,"SOLGALEO","capture-a")
        self.g.terminal(res,replace(self.base,pc=(t,)))
        for bad in (replace(self.t,title_number=2),replace(self.t,challenger="KUKUI"),
                    replace(self.t,final_won=False),replace(self.t,authority=object()),
                    replace(self.t,campaign=object()),replace(self.t,elite_four_wins=frozenset(("ACEROLA",)))):
            with self.assertRaises(Refused): self.g.local_title(bad)
        self.g.leave(v,self.move)
        for bad in (Visit(self.move,self.c,"alola:usum:ruins_of_conflict",POINT,2),
                    Visit(self.move,self.c,BRIDGE,"other_spot",2),v):
            with self.assertRaises(Refused): self.g.visit(bad)
        self.assertEqual(self.g.offers(self.visit(2)),())

    def test_fake_catch_copy_duplicates_and_mutations_never_count(self):
        self.g.story_window(self.w)
        v=self.visit(1)
        self.g.choose(v,"SOLGALEO")
        t,res=self.begin(v,"SOLGALEO","capture-a")
        for bad in (self.base,replace(self.base,pc=(replace(t),)),replace(self.base,pc=(t,t)),
                    replace(self.base,pc=(t,),party=()),replace(self.base,authority=object(),pc=(t,)),
                    replace(self.base,party=(self.starter,t),pc=(t,))):
            with self.assertRaises(Refused): self.g.terminal(res,bad)
            self.assertEqual(self.g.captures,())
        for bad in (replace(res,authority=object()),replace(res,battle=object()),
                    replace(res,visit=replace(v)),replace(res,target=replace(t))):
            with self.assertRaises(Refused): self.g.terminal(bad,replace(self.base,pc=(t,)))
        good=replace(self.base,pc=(t,))
        self.g.terminal(res,good)
        with self.assertRaises(Refused): self.g.terminal(res,good)

    def test_no_interchangeable_other_external_target_or_misdirected_cadence(self):
        self.g.story_window(self.w)
        self.g.local_title(self.t)
        v=self.visit(1)
        self.g.choose(v,"SOLGALEO")
        for bad in (Target("SOLGALEO",59,"wrong-level"),Target("LUNALA",60,"wrong-species"),
                    Target("SOLGALEO",60,"owned-original")):
            with self.assertRaises(Refused):
                self.g.start(v,actor=self.battle,battle=object(),target=bad,before=self.base)
        _t,res=self.begin(v,"SOLGALEO","valid")
        with self.assertRaises(Refused): self.g.leave(v,self.move)
        self.g.terminal(replace(res,outcome="storage_failed"),self.base)
        self.assertEqual(self.g.captures,())
        self.assertEqual(self.g.offers(v),())
        self.g.leave(v,self.move)
        self.assertEqual(self.g.offers(self.visit(2)),("SOLGALEO",))

    def test_owned_other_final_same_personality_does_not_reopen_catch(self):
        self.g.story_window(self.w)
        self.g.local_title(self.t)
        v=self.visit(1)
        self.g.choose(v,"SOLGALEO")
        t,res=self.begin(v,"SOLGALEO","already-captured")
        self.g.terminal(res,replace(self.base,pc=(t,)))
        self.g.leave(v,self.move)
        v=self.visit(2)
        # Hook history cannot be bypassed by exchanging or removing captured creature.
        with self.assertRaises(Refused):
            self.begin(v,"LUNALA","already-captured",self.base)
        self.assertEqual(self.g.offers(v),("LUNALA",))

if __name__=="__main__":
    unittest.main()
