"""No game, writable save, badge or materialized transfer in this harness."""
from copy import deepcopy
from dataclasses import replace
import unittest

import alola_hau01_gate as g


class GateTest(unittest.TestCase):
    def setUp(self):
        self.spec,self.route,self.topology,self.capsule=g.specs()

    def choose(self,t,accepted=True,nonce="qa-fight000001",p=(7,5),mid=6010):
        return g.choose(t,accepted=accepted,nonce=nonce,map_id=mid,pos=p)

    def trial(self,edition="ULTRA_SUN",starter="ROWLET",session="qa-session0001"):
        return g.start_qa(session,edition,starter)

    def test_both_editions_three_rosters_win_and_loss(self):
        table=g.verify_spec(self.spec,self.route,self.topology,self.capsule)
        for ed in g.EDITIONS:
            for starter in table:
                for result in ("win","loss"):
                    with self.subTest(ed=ed, starter=starter,result=result):
                        t=self.choose(self.trial(ed,starter))
                        self.assertEqual(table[starter],t.pending.expected)
                        out=g.Outcome(t.pending,result,True)
                        after=g.resolve(t,out)
                        self.assertTrue(after.eligible_only_in_fixture)
                        self.assertFalse(after.map_materialized)
                        self.assertFalse(after.grants_badge)
                        self.assertIs(after,g.resolve(after,out))
                        self.assertIs(after,self.choose(after))

    def test_decline_does_not_open_and_can_return(self):
        t=self.trial()
        self.assertIs(t,self.choose(t,accepted=False,nonce=None))
        self.assertFalse(t.eligible_only_in_fixture)
        self.assertIsNotNone(self.choose(t).pending)

    def test_early_or_spurious_result_stays_closed(self):
        t=self.trial()
        a=self.choose(t)
        b=self.choose(self.trial(session="qa-session0002"))
        for event in (g.Outcome(b.pending,"win",True),
                      g.Outcome(replace(a.pending,key="alola:usum:iki_festival:hau"),"win",True),
                      g.Outcome(replace(a.pending,edition="ULTRA_MOON"),"loss",True),
                      g.Outcome(a.pending,"win",False),g.Outcome(a.pending,"win",1)):
            self.assertIs(a,g.resolve(a,event))
        self.assertIs(t,g.resolve(t,g.Outcome(a.pending,"win",True)))

    def test_ambiguous_outcomes_never_materialize(self):
        for result in ("draw","cancel","abort","escape","unrecognized"):
            a=self.choose(self.trial())
            out=g.resolve(a,g.Outcome(a.pending,result,True))
            self.assertFalse(out.eligible_only_in_fixture)
            self.assertFalse(out.map_materialized)

    def test_retry_may_not_reuse_token(self):
        a=self.choose(self.trial())
        b=g.resolve(a,g.Outcome(a.pending,"abort",True))
        self.assertIsNone(b.pending)
        with self.assertRaisesRegex(ValueError,"replayed"):
            self.choose(b)
        c=self.choose(b,nonce="qa-fight000002")
        self.assertIs(c,g.resolve(c,g.Outcome(a.pending,"win",True)))
        self.assertTrue(g.resolve(c,g.Outcome(c.pending,"loss",True)).eligible_only_in_fixture)

    def test_refuse_unsupported_variants_source_and_gate_moves(self):
        for edition,starter in (("SUN","ROWLET"),("MOON","LITTEN"),("ULTRA_SUN","PIKACHU")):
            with self.assertRaisesRegex(ValueError,"synthetic USUM"):
                self.trial(edition,starter)
        self.assertRaisesRegex(ValueError,"unowned map",self.choose,self.trial(),mid=6000)
        self.assertRaisesRegex(ValueError,"moved approach",self.choose,self.trial(),p=(7,1))

    def test_no_festival_roster_and_no_live_activation(self):
        bad=deepcopy(self.spec)
        bad["teams"]["ROWLET"]["level"]=7
        with self.assertRaisesRegex(ValueError,"unpinned"):
            g.verify_spec(bad,self.route,self.topology,self.capsule)
        self.spec["materialize"]=True
        with self.assertRaisesRegex(ValueError,"may not write"):
            g.verify_spec(self.spec,self.route,self.topology,self.capsule)

    def test_reject_an_opened_or_relocated_capsule(self):
        self.capsule["enabled_links"]=1
        with self.assertRaisesRegex(ValueError,"sealed"):
            g.verify_spec(self.spec,self.route,self.topology,self.capsule)


if __name__=="__main__":
    unittest.main()
