from copy import deepcopy
from hashlib import sha256
import unittest
from alola_hala_trainer_payload import plan_data,prepared,validate


class HalaTrainerPayload(unittest.TestCase):
    def setUp(self): self.p=plan_data()

    def test_real_pbs_team_held_item_and_scratch_title(self):
        b=prepared(self.p)
        self.assertIn(b"[GENTLEMAN,Hala QA Melemele,0]",b)
        self.assertEqual(b.count(b"Pokemon = "),3)
        self.assertIn(b"Ability = GUTS",b)
        self.assertIn(b"Ability = THICKFAT",b)
        self.assertIn(b"Ability = IRONFIST",b)
        self.assertIn(b"Item = FIGHTINIUMZ",b)
        self.assertNotIn(b"ALLOUTPUMMELING",b)
        self.assertEqual(sha256(b).hexdigest(),sha256(prepared(self.p)).hexdigest())

    def test_wrong_edition_move_and_level_refuse(self):
        for role,value in (("species","MANKEY"),("level",16),("moves",["CROSSCHOP"])):
            p=deepcopy(self.p)
            p["party"][0][role]=value
            with self.assertRaisesRegex(ValueError,"source team"):
                validate(p)

    def test_production_arming_and_unlocked_rewards_are_refused(self):
        for update in ({"activate":True},{"grant_rewards":True},{"region_travel":True},
                       {"event_opcodes":[301,0]},{"map":6001},{"trainer_key":["GENTLEMAN","Hala",0]}):
            with self.assertRaisesRegex(ValueError,"activation"):
                validate({**self.p,**update})


if __name__=="__main__":
    unittest.main()
