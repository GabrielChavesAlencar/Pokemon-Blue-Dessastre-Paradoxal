import unittest
from alola_kalae_bay import check, geometry, load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class KalaeBay(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_dry_arrival_and_no_runtime(self):
        self.assertEqual((160,2,0,0), tuple(self.report[k] for k in
            ("marine_cells","sealed_fronts","opened_ports","events")))
        obj=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((34,27,{},[],False),tuple(obj.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_cave_sea_and_rim_negative_probes(self):
        for point,label in (((14,3),"cave"),((23,20),"coast"),((23,21),"sea"),((33,15),"boundary")):
            with self.subTest(point=point):
                with self.assertRaisesRegex(ValueError,label):
                    check(self.p,self.layers,self.walls-{point})

    def test_does_not_adopt_cave_id_open_ride_or_enable_effects(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6037})
        for q in ({"effects":1},{"ports":{**self.p["ports"],"bay_water":True}}):
            with self.assertRaisesRegex(ValueError,"inactive"):
                geometry({**self.p,**q})


if __name__=="__main__":
    unittest.main()
