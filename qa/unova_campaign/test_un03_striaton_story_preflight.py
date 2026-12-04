import unittest

from un03_striaton_story_preflight import LEADERS, Trial, apply_fixture as step, audit, smoke

class StriatonStoryPreflightTest(unittest.TestCase):
    def setUp(self):
        self.base=Trial("SNIVY")
        self.arrival=step(self.base,"arrival",route2_after_n=True)
        self.win=step(self.arrival,"gym_win",leader="CHILI",outcome="WIN")
        self.badge=step(self.win,"trio")

    def test_all_three_starters_match_both_contracts(self):
        self.assertEqual(audit()["leader_by_starter"],LEADERS)
        smoke()

    def test_arrival_needs_route2_after_n(self):
        self.assertIs(step(self.base,"arrival"),self.base)
        self.assertEqual(self.arrival.earned,{"ARRIVED"})

    def test_wrong_leader_loss_and_draw_do_not_award(self):
        for leader,outcome in (("CRESS","WIN"),("CHILI","LOSS"),("CHILI","DRAW")):
            self.assertIs(step(self.arrival,"gym_win",leader=leader,outcome=outcome),self.arrival)
        self.assertIs(step(self.arrival,"trio"),self.arrival)

    def test_one_local_trio_and_one_emerald(self):
        self.assertEqual(self.badge.earned-{"ARRIVED","WIN_LATCH"},{"TRIO","ESMERALDA"})
        self.assertIs(step(self.badge,"trio"),self.badge)
        self.assertIs(step(self.win,"trio",location="KANTO"),self.win)

    def test_cut_requires_all_local_checks(self):
        args={"local_hm":True,"compatible_party":True,"native_event_unverified":True}
        for key in args:
            bad={**args,key:False}
            self.assertIs(step(self.badge,"cut_field",**bad),self.badge)
        self.assertIs(step(self.win,"cut_field",**args),self.win)
        self.assertIs(step(self.badge,"cut_field",location="SINNOH",**args),self.badge)
        self.assertIn("LOCAL_CUT_OPENED",step(self.badge,"cut_field",**args).earned)

    def test_rescue_and_cgear_after_cut_and_win(self):
        self.assertIs(step(self.badge,"c_gear"),self.badge)
        self.assertIs(step(self.badge,"dreamyard_rescue",outcome="WIN"),self.badge)
        cleared=step(self.badge,"cut_field",local_hm=True,compatible_party=True,native_event_unverified=True)
        self.assertIs(step(cleared,"dreamyard_rescue",outcome="LOSS"),cleared)
        rescued=step(cleared,"dreamyard_rescue",outcome="WIN")
        complete=step(rescued,"c_gear")
        self.assertIn("C_GEAR",complete.earned)
        self.assertIs(step(complete,"c_gear"),complete)

    def test_does_not_formally_add_cgear_to_g01_exit(self):
        r=audit()
        self.assertTrue(r["c_gear_is_not_g01_ch03_gate"])
        self.assertFalse(r["can_open_UN03"])
        self.assertFalse(r["can_install"])
