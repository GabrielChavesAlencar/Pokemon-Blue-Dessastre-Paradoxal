from copy import deepcopy
import unittest
from alola_verdant_trial_source_contract import TRACE,check,next_reference,read_plan


class VerdantTrialReference(unittest.TestCase):
    def setUp(self):
        self.p=read_plan()

    def test_both_edition_ordered_prerequisites(self):
        for version in ("ULTRA_SUN","ULTRA_MOON"):
            for i,k in enumerate(TRACE):
                self.assertEqual(next_reference(self.p,version,TRACE[:i],True),k)
            self.assertEqual(next_reference(self.p,version,TRACE,True),"normalium_z_source_milestone")

    def test_ambush_blackout_skipped_grunt_or_wrong_edition_never_advance(self):
        for wins in (("den_second",),("den_first","den_first"),("den_first","den_second","den_final"),
                     TRACE[:2]+("blackout",),TRACE[:4]+("wild_battle",),TRACE+("totem",)):
            self.assertIsNone(next_reference(self.p,"ULTRA_MOON",wins,True))
        self.assertIsNone(next_reference(self.p,"MOON",TRACE,True))
        self.assertIsNone(next_reference(self.p,"ULTRA_MOON",TRACE,False))

    def test_moon_form_sun_ally_and_item_source_are_exact(self):
        for edition,key,row in (("ULTRA_MOON","totem",["RATICATE",0,12]),
                               ("ULTRA_SUN","ally",["YUNGOOS",0,11])):
            p=deepcopy(self.p)
            p["variants"][edition][key]=row
            with self.assertRaisesRegex(ValueError,"roster"):
                check(p)
        with self.assertRaisesRegex(ValueError,"reward"):
            check({**self.p,"reward_after_win":"FIRIUMZ"})

    def test_must_stay_sealed(self):
        for k,v in (("reference_id",6033),("active",True),("staged",True),("candidate_only",False)):
            with self.assertRaisesRegex(ValueError,"activation"):
                check({**self.p,k:v})


if __name__=="__main__":
    unittest.main()
