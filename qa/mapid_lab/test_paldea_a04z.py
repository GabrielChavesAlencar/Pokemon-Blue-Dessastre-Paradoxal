"""Source-only A04z layout, guard serialization and nonce checks."""
from copy import deepcopy
import unittest

import paldea_a04z_mesagoza_south_gate as gate

class SouthGateFixture(unittest.TestCase):
    def setUp(self):
        self.layout=gate.cabo.json_read(gate.cabo.HERE/"paldea_mesagoza_sealed_compound.json")
        self.good=gate.cabo.HERE/"paldea_a04z_mesagoza_south_native.rb"
        self.table=[15]*4400
        self.table[387]=0

    def candidate(self,mid):
        p=gate.POINTS[mid]
        width,height=(58,52) if mid==8012 else (54,44)
        planes=[[387]*(width*height),[1185]*(width*height),[0]*(width*height)]
        cx,cy=p["cap"]
        sx,sy=p["approach"]
        planes[1][cx+cy*width]=gate.EXPECTED_CAP
        planes[1][sx+sy*width]=0
        raw=gate.cabo.pack({"width":width,"height":height},1,planes)
        m=gate.cabo.loads(raw)
        if mid==8012:
            m.attrs["@events"]={n:gate.ruby("RPG::Event",id=n,name=b"synthetic unit fixture",x=n,y=1,
              pages=[gate.event_page(script="nil",touch=False)]) for n in (1,2)}
        return gate.cabo.serialize(m,gate.EVENT_CLASSES)

    def test_anchored_pair_cannot_be_widened_by_manifest(self):
        gate.assure_contract(self.layout)
        bad=deepcopy(self.layout)
        bad["pairs"][0]["city"]["cap"]=[27,43]
        with self.assertRaisesRegex(ValueError,"exact south pair"):
            gate.assure_contract(bad)

    def test_two_exact_guarded_pages_and_unmodified_prior_events(self):
        for mid in gate.IDS:
            with self.subTest(mid=mid):
                original=gate.cabo.loads(self.candidate(mid)).attrs
                staged=gate.cabo.loads(gate.overlay(self.candidate(mid),mid,self.table)).attrs
                self.assertEqual(staged["@data"],original["@data"])
                self.assertEqual({k:v for k,v in staged["@events"].items() if k!=gate.ID},original["@events"])
                gate.verify_event(mid,staged["@events"][gate.ID])
                bad=deepcopy(staged["@events"][gate.ID])
                bad.attrs["@pages"][1].attrs["@list"].pop(0)
                with self.assertRaisesRegex(ValueError,"inert cold page"):
                    gate.verify_event(mid,bad)
                bad=deepcopy(staged["@events"][gate.ID])
                bad.attrs["@pages"][1].attrs["@list"][1].attrs["@parameters"][1]=8013
                with self.assertRaisesRegex(ValueError,"inert cold page"):
                    gate.verify_event(mid,bad)

    def test_substituted_existing_gate_fails_closed(self):
        world=gate.cabo.loads(self.candidate(8002))
        world.attrs["@events"]={gate.ID:gate.gate_event(8002)}
        with self.assertRaisesRegex(ValueError,"unexpected"):
            gate.overlay(gate.cabo.serialize(world,gate.EVENT_CLASSES),8002,self.table)

    def test_both_outcomes_and_actual_traversal_witness_shape(self):
        nonce="012345678901234567890123"
        for name,value in gate.ATTEMPTS.items():
            case={"case":name,"decision":value}
            rows=[nonce,gate.MARKER,name,str(value),"2","3","8012,28,1","sealed_again",
                  "same_party_wallet_bag_respawn","no_save"]
            self.assertEqual(gate.verify_witness("\n".join(rows),nonce,case)["decision"],value)
            for i in (0,3,4,5,6,7,8,9):
                broken=rows[:]
                broken[i]="invalid"
                with self.assertRaisesRegex(ValueError,"invalid native"):
                    gate.verify_witness("\n".join(broken),nonce,case)


if __name__=="__main__":
    unittest.main()
