import copy
import unittest
from alola_hauoli_shopping import check, geometry, load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class FirstShoppingStreet(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.result=geometry(self.p)

    def test_reach_visual_facades_without_shops_or_effects(self):
        self.assertEqual((5,2,0,0),tuple(self.result[k] for k in
            ("facade_count","yards","opened_doors","events")))
        obj=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((48,38,{},[],False),tuple(obj.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_source_landmark_order_and_exact_identity(self):
        p=copy.deepcopy(self.p)
        p["anchors"]["salon"],p["anchors"]["mall"]=p["anchors"]["mall"],p["anchors"]["salon"]
        with self.assertRaisesRegex(ValueError,"adaptation markers"):
            geometry(p)
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6002})

    def test_both_lawns_fail_closed_if_threshold_opened(self):
        for yard in self.p["lawns"]:
            with self.subTest(yard=yard):
                with self.assertRaisesRegex(ValueError,"yard"):
                    check(self.p,self.layers,self.walls-{tuple(yard["gate"])})

    def test_no_route_or_facade_door(self):
        with self.assertRaisesRegex(ValueError,"cap"):
            check(self.p,self.layers,self.walls-{(47,35)})
        with self.assertRaisesRegex(ValueError,"facade"):
            check(self.p,self.layers,self.walls-{(35,31)})
        q=copy.deepcopy(self.p)
        q["ports"]["building_doors"]=True
        with self.assertRaisesRegex(ValueError,"opened"):
            geometry(q)


if __name__=="__main__":
    unittest.main()
