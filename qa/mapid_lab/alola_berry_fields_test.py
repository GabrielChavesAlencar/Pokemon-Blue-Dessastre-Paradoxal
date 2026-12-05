import unittest
from copy import deepcopy
from alola_berry_fields import check,geometry,load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class BerryFields(unittest.TestCase):
    def setUp(self):
        self.plan=load_plan()
        self.layers,self.walls,self.report=geometry(self.plan)

    def test_soil_and_detached_round_trip(self):
        self.assertEqual((4,162,0,0),tuple(self.report[k] for k in
            ("beds","cultivated_cells","enabled_events","enabled_doors")))
        m=loads(map_bytes(self.plan,self.layers,1))
        self.assertEqual((36,31,{},[],False,False),tuple(m.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")))

    def test_route_and_farmhouse_remain_closed(self):
        for pt,word in (((4,30),"perimeter"),((26,8),"farmhouse"),((18,25),"dry access")):
            with self.subTest(pt=pt):
                replacement=self.walls|{pt} if pt not in self.walls else self.walls-{pt}
                with self.assertRaisesRegex(ValueError,word):
                    check(self.plan,self.layers,replacement)

    def test_no_berry_handler_or_transfer_can_be_enabled(self):
        for p in ({**self.plan,"enabled_events":1},{**self.plan,"reference_id":6035}):
            with self.assertRaises(ValueError):
                geometry(p)
        p=deepcopy(self.plan)
        p["caps"]["route_02"]=True
        with self.assertRaisesRegex(ValueError,"stay closed"):
            geometry(p)


if __name__=="__main__":
    unittest.main()
