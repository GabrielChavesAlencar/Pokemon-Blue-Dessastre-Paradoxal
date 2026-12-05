import unittest
from alola_route03_north import check, geometry, load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class Route03North(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_two_dry_lanes_and_no_runtime_effects(self):
        self.assertEqual((2,160,3,0,0), tuple(self.report[k] for k in
            ("dry_lanes","cliff_cells","sealed_approaches","event_count","opened_ports")))
        obj=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((43,29,{},[],False),tuple(obj.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_caps_remain_closed(self):
        for pt in ((0,14),(35,0),(35,28)):
            with self.subTest(pt=pt):
                with self.assertRaisesRegex(ValueError,"edge opened"):
                    check(self.p,self.layers,self.walls-{pt})

    def test_no_cliff_bypass(self):
        with self.assertRaisesRegex(ValueError,"cliff"):
            check(self.p,self.layers,self.walls-{(20,10)})
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6036})

    def test_cannot_activate_travel_or_the_meadow(self):
        for change in ({"events":1},{"caps":{**self.p["caps"],"meadow":True}}):
            with self.assertRaisesRegex(ValueError,"sealed"):
                geometry({**self.p,**change})


if __name__=="__main__":
    unittest.main()
