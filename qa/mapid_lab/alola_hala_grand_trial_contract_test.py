from copy import deepcopy
import unittest
from alola_hala_grand_trial_contract import EXPECTED, check, load_plan, preview


class HalaSource(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()

    def test_source_only_three_prior_receipts(self):
        for n in range(len(EXPECTED)):
            self.assertEqual(preview(self.p,True,EXPECTED[:n],"win"),"withheld")
        self.assertEqual(preview(self.p,False,EXPECTED,"win"),"withheld")
        self.assertEqual(preview(self.p,True,EXPECTED[::-1],"win"),"withheld")
        self.assertEqual(preview(self.p,True,EXPECTED,"win"),"source_post_victory_milestones")

    def test_no_source_credit_for_loss_or_refusal(self):
        for outcome in ("loss","decline","blackout","wild_battle"):
            self.assertEqual(preview(self.p,True,EXPECTED,outcome),"no_source_win_credit")

    def test_edition_team_and_fallback_identity(self):
        with self.assertRaisesRegex(ValueError,"role"):
            check({**self.p,"edition":"SM"})
        p=deepcopy(self.p)
        p["team"][0][0]="MANKEY"
        with self.assertRaisesRegex(ValueError,"team"):
            check(p)
        for k,v in (("is_original_hala",True),("bind",True),("name","NPC_USUM_Hala")):
            p=deepcopy(self.p)
            p["walking_candidate"][k]=v
            with self.assertRaisesRegex(ValueError,"fallback"):
                check(p)

    def test_rewards_and_progression_links_never_active(self):
        for k in ("awards_live","region_linked"):
            with self.assertRaisesRegex(ValueError,"activates"):
                check({**self.p,k:True})


if __name__=="__main__":
    unittest.main()
