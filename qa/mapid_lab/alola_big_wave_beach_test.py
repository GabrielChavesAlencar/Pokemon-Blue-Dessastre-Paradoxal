import unittest
from alola_big_wave_beach import check,geometry,load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class BigWaveBeach(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_static_terrain_and_no_effects(self):
        self.assertEqual((128,6,3,0,0),tuple(self.report[k] for k in
            ("sea_cells","ramp_cells","sealed_fronts","opened_ports","events")))
        obj=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((41,34,{},[],False),tuple(obj.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_route_water_and_cave_negative_probes(self):
        for pt,msg in (((40,7),"external"),((5,22),"coast"),((12,31),"Sandy Cave"),((4,22),"coast")):
            with self.subTest(pt=pt):
                with self.assertRaisesRegex(ValueError,msg):
                    check(self.p,self.layers,self.walls-{pt})

    def test_no_descent_bypass(self):
        with self.assertRaisesRegex(ValueError,"bypasses"):
            check(self.p,self.layers,self.walls-{(20,11),(20,12)})

    def test_reservation_open_port_or_effect_are_refused(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6032})
        for q in ({**self.p,"effects":1},{**self.p,"ports":{**self.p["ports"],"sea_west":True}}):
            with self.assertRaisesRegex(ValueError,"inactive"):
                geometry(q)


if __name__=="__main__":
    unittest.main()
