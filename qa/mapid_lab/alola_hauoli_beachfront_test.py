import copy
import json
import unittest
from alola_hauoli_beachfront import ANCHORS, check, geometry, load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class Beachfront(unittest.TestCase):
    def setUp(self):
        self.plan=load_plan()
        self.layers,self.blocked,self.result=geometry(self.plan)

    def test_all_land_connected_but_no_water_or_event(self):
        self.assertEqual((160,6,3),tuple(self.result[k] for k in ("sea_cells","ramp_cells","caps")))
        self.assertGreater(self.result["dry_cells"],690)
        obj=loads(map_bytes(self.plan,self.layers,1))
        self.assertEqual(({},[],False),tuple(obj.attrs[k] for k in
                         ("@events","@encounter_list","@autoplay_bgm")))

    def test_fail_closed_on_road_and_shore(self):
        for point,label in (((41,10),"road edge"),((0,10),"road edge"),((19,24),"seawall"),((19,25),"seawall")):
            with self.subTest(point=point):
                with self.assertRaisesRegex(ValueError,label):
                    check(self.plan,self.layers,self.blocked-{point})

    def test_fail_closed_on_extra_ramp(self):
        with self.assertRaisesRegex(ValueError,"bypass"):
            check(self.plan,self.layers,self.blocked-{(32,15),(32,16),(33,15),(33,16)})

    def test_fail_closed_on_opened_gate_or_new_id(self):
        bad=copy.deepcopy(self.plan)
        bad["ports"]["shopping_west"]=True
        with self.assertRaisesRegex(ValueError,"opened road"):
            geometry(bad)
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.plan,"reference_id":6002})


if __name__=="__main__":
    unittest.main()
