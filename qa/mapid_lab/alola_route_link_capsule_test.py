"""No Game.exe, disk overlays or permissions needed to test the inert capsule."""
from copy import deepcopy
import json
import unittest

import alola_route_link_capsule as cap
from stage import serialize
from server.ruby_marshal import loads


class CapsuleTest(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((cap.opening.iki.HERE/"alola_route_link_capsule.json").read_text(encoding="utf8"))
        self.plans,_=cap.opening.routes()
        self.raw,self.index=cap.fixture(self.plans)

    def test_two_dormant_events_and_exact_restore(self):
        result,escrow,proposal=cap.preview(self.spec,self.plans,self.raw,self.index,1)
        self.assertEqual(proposal[6000],{"code":201,"parameters":[0,6010,7,2,2,0]})
        self.assertEqual(proposal[6010],{"code":201,"parameters":[0,6000,14,24,8,0]})
        for mid in cap.OWNERS:
            ev=loads(result[mid]).attrs["@events"][1]
            self.assertEqual([0],[c.attrs["@code"] for c in ev.attrs["@pages"][0].attrs["@list"]])
        self.assertEqual(result[6028],self.raw[6028])
        self.assertEqual(self.raw,cap.rollback(result,self.index,escrow))

    def test_moved_return_target_and_mahalo_link_rejected(self):
        wrong=deepcopy(self.spec)
        wrong["claims"][0]["landing"]=[14,25]
        with self.assertRaisesRegex(ValueError,"moved"):
            cap.preview(wrong,self.plans,self.raw,self.index,1)
        wrong=deepcopy(self.spec)
        wrong["claims"][0]["destination_id"]=6028
        with self.assertRaisesRegex(ValueError,"moved"):
            cap.preview(wrong,self.plans,self.raw,self.index,1)

    def test_live_claim_and_open_cap_rejected(self):
        wrong=deepcopy(self.spec)
        wrong["enabled_transfer_commands"]=1
        with self.assertRaisesRegex(ValueError,"dormant"):
            cap.preview(wrong,self.plans,self.raw,self.index,1)
        self.plans[6000][2].remove((14,26))
        with self.assertRaisesRegex(ValueError,"missing cap"):
            cap.preview(self.spec,self.plans,self.raw,self.index,1)

    def test_wrong_index_owner_and_modified_map_rejected(self):
        idx=loads(self.index)
        idx[6010].attrs["@name"]=b"Another Route"
        with self.assertRaisesRegex(ValueError,"exact authored owners"):
            cap.preview(self.spec,self.plans,self.raw,serialize(idx),1)
        bad=dict(self.raw)
        obj=loads(bad[6000])
        obj.attrs["@width"]=999
        bad[6000]=serialize(obj)
        with self.assertRaisesRegex(ValueError,"not the sealed terrain"):
            cap.preview(self.spec,self.plans,bad,self.index,1)

    def test_tampered_bytes_do_not_overwrite_other_work(self):
        result,escrow,_=cap.preview(self.spec,self.plans,self.raw,self.index,1)
        with self.assertRaisesRegex(ValueError,"index or preview"):
            cap.rollback({**result,6028:b"new unrelated version"},self.index,escrow)
        with self.assertRaisesRegex(ValueError,"index or preview"):
            cap.rollback(result,self.index+b"x",escrow)


if __name__=="__main__":
    unittest.main()
