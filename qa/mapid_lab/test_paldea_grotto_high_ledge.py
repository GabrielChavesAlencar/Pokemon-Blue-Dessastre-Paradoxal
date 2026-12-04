import json
import unittest
from copy import deepcopy
from hashlib import sha256

import paldea_grotto_high_ledge as ledge


class UpperLedge(unittest.TestCase):
    def setUp(self):
        self.poco,self.cave,self.reg,self.catalog=ledge.source_inputs()
        self.pp=ledge.poco.terrain(self.poco)
        self.cp=ledge.cave.terrain(self.cave)
        self.r=ledge.kanto.json_read(ledge.kanto.HERE/"paldea_grotto_high_ledge_receipt.json")
        self.flags=[0]*4400
        values={int(k):v for k,v in self.r["used_passage_nibbles"].items()}
        used={x for z in [self.pp,self.cp] for l in z for x in l if x}|{ledge.STONE,ledge.CAP}
        self.assertEqual(values.keys(),used)
        self.assertTrue(all(type(v) is int and 0<=v<=15 for v in values.values()))
        for i,flag in values.items(): self.flags[i]=flag

    def result(self):
        return ledge.plan(self.poco,self.cave,self.pp,self.cp,self.flags,self.r["slot"])

    def test_exact_candidate_and_no_early_exit(self):
        ledge.own(self.reg,self.catalog)
        self.assertEqual(self.r["archive_sha256"],ledge.ARCHIVE)
        self.assertEqual(self.r["bytes_written"],0)
        self.assertEqual(self.r["prior_rows"],221)
        self.assertEqual(self.r["palette"],"Outside")
        raw,proof=self.result()
        self.assertEqual(sha256(raw).hexdigest(),"7e03c1821f07e03c7b5d52e5c3459ad55f4d955a75b64ff15ed4727b7bdb4f71")
        self.assertEqual(proof,self.r["proof"])
        self.assertEqual([proof[k] for k in ("rim_cells","upper_cells","actual_transfer_events",
                                            "before_regular_land","candidate_regular_land")],[14,6,0,856,836])
        self.assertFalse(proof["integrated"])
        self.assertFalse(proof["native_tested"])
        self.assertEqual(ledge.kanto.loads(raw).attrs["@events"],{})
        print(ledge.MARKER,json.dumps({
            k:proof[k] for k in ("rim_cells","upper_cells","events","native_tested","candidate_sha256")}))

    def test_existing_poco_and_grotto_remain_pristine(self):
        before=deepcopy(self.pp),deepcopy(self.cp)
        self.result()
        self.assertEqual((self.pp,self.cp),before)
        self.pp[0][0]=0
        with self.assertRaisesRegex(ValueError,"exact source-mode Poco"):
            self.result()
        self.pp=before[0]
        self.cp[0][0]=0
        with self.assertRaisesRegex(ValueError,"exact source-mode upper cave"):
            self.result()

    def test_wrong_farol_or_lower_cave_is_not_a_destination(self):
        entry=next(x for x in self.cave["sealed_exits"] if x["role"]=="upper_return")
        entry["target_key"]="paldea:sv:initial_lighthouse"
        with self.assertRaisesRegex(ValueError,"exact high Grotto"):
            self.result()

    def test_proposal_never_grants_mount_rewards_or_reverse_shortcut(self):
        for edition,guide in (("scarlet","KORAIDON"),("violet","MIRAIDON")):
            d=ledge.condition(edition)
            self.assertEqual(d["guide"],guide)
            self.assertEqual(d["trigger"],"rescue_after_houndoom_not_wild_victory")
            self.assertEqual(d["origin"],[8029,33,4])
            self.assertEqual(d["arrival"],[8028,25,9])
            self.assertFalse(d["party_mutation"])
            self.assertEqual(d["grants"],[])
            self.assertFalse(d["active"])
            self.assertFalse(d["one_way_future_descent"]["climb_back_or_reverse_allowed"])
        with self.assertRaises(ValueError):
            ledge.condition("legacy_visitor")

    def test_wrong_mask_or_removed_owner_fails_without_opening(self):
        self.flags[ledge.CAP]=0
        with self.assertRaises(ValueError):
            self.result()
        self.reg["maps"][ledge.cave.KEY]["state"]="implemented"
        with self.assertRaises(ValueError):
            ledge.own(self.reg,self.catalog)


if __name__=="__main__":
    unittest.main()
