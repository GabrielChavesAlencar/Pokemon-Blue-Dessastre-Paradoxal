import unittest
from copy import deepcopy
import json

import paldea_grotto_descent as a03i


class Descent(unittest.TestCase):
    def setUp(self):
        self.p,self.g,self.r,self.prior=a03i.inputs()

    def test_exact_dry_candidate_goes_east_and_never_ascends(self):
        out=a03i.audit(self.p,self.g,self.r,self.prior)
        self.assertEqual(out["map_id"],8028)
        self.assertEqual(out["descent"],("jump",(28,10)))
        self.assertEqual(out["reverse"],("blocked",(28,10)))
        self.assertEqual(out["side_inputs_blocked"],2)
        self.assertEqual(out["changed_candidate_cells"],1)
        self.assertEqual(out["transfer_events"],0)
        self.assertEqual(out["files_written"],0)
        self.assertFalse(out["installed"])
        self.assertFalse(out["native_executed"])
        print(a03i.MARKER,json.dumps(out,sort_keys=True))

    def test_no_relabelled_or_bidirectional_ledge(self):
        for change in ({"terrain":0},{"mask":7},{"mask":0},{"priority":1}):
            q=deepcopy(self.r)
            q["used"]["1205"].update(change)
            with self.assertRaisesRegex(ValueError,"authored east-ledge"):
                a03i.audit(self.p,self.g,q,self.prior)

    def test_destination_must_remain_safe_plain_floor_and_historical_base(self):
        q=deepcopy(self.r)
        q["used"]["486"]["mask"]=15
        with self.assertRaisesRegex(ValueError,"one-way edge"):
            a03i.audit(self.p,self.g,q,self.prior)
        q=deepcopy(self.r)
        q["positions"]["landing"]=[385,0,0]
        with self.assertRaisesRegex(ValueError,"altered local"):
            a03i.audit(self.p,self.g,q,self.prior)
        q=deepcopy(self.r)
        q["baseline_sha"]="f"*64
        with self.assertRaisesRegex(ValueError,"unknown Kanto source"):
            a03i.audit(self.p,self.g,q,self.prior)


if __name__=="__main__":
    unittest.main()
