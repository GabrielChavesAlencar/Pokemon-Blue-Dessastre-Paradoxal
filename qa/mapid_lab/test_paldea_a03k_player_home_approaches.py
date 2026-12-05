from copy import deepcopy
import unittest
import paldea_a03k_player_home_approaches as k


class PlayerHomeApproaches(unittest.TestCase):
    def setUp(self):
        read=lambda file:k.cabo.json_read(k.cabo.HERE/file)
        self.outer=read("paldea_cabo_poco_layout.json")
        self.p=k.cabo.layout(self.outer)
        self.h=k.home.geometry()
        self.ip,self.priority,self.op=k.exact_pass(read("paldea_academy_foyer_palette_receipt.json"),
                                                  read("paldea_lighthouse_road_receipt.json"))

    def audit(self,ports=None):
        return k.audit(self.outer,self.h,self.ip,self.priority,self.p,self.op,ports)

    def test_complete_2d_route_no_event_or_transfer(self):
        r=self.audit()
        self.assertEqual(r["lengths"],{"up":(20,20),"down":(28,28),"porch":(5,5)})
        self.assertEqual((r["steps"],len(r["closed_caps"]),r["expected_future_touch_pairs"]),(106,4,2))
        self.assertEqual(r["live_transfers"],0)
        self.assertFalse(any(r[z] for z in ("mapinfos_written","region_owner_created",
                                           "fallback_or_spawn_certified","installed")))
        print(k.MARKER,r)

    def test_wrong_house_or_retrigger_landing_rejected(self):
        for bad in ((8000,(27,18),8,(27,17),(8027,26,24,8)),
                    (8000,(10,12),8,(10,11),(8027,26,25,8))):
            wrong=deepcopy(k.PORTS)
            wrong["front_entry"]=bad
            with self.assertRaisesRegex(ValueError,"four audited reciprocal"):
                self.audit(wrong)

    def test_facade_must_not_be_cleared(self):
        self.p[1][10+11*self.outer["width"]]=0
        with self.assertRaisesRegex(ValueError,"terrain bytes"):
            self.audit()

    def test_mask_and_reverse_traversal_fail_on_one_blocked_direction(self):
        self.op[self.p[0][10+13*self.outer["width"]]]=1
        with self.assertRaisesRegex(ValueError,"step blocked"):
            k.walk.leg(self.p,self.outer["width"],self.outer["height"],self.op,k.plans()["porch"][1])


if __name__=="__main__":
    unittest.main()
