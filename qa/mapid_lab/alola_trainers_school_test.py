import copy
import unittest
from alola_trainers_school import ID,KEY,finish,geometry,load_plan,map_bytes
from server.ruby_marshal import loads


class TrainersSchool(unittest.TestCase):
    def setUp(self):
        self.d,self.role=load_plan()
        self.layers,self.blocked=geometry(self.d)

    def test_deterministic_dry_exterior_and_existing_reference(self):
        self.assertEqual((6030,KEY,276),(self.d["reference_id"],self.d["key"],self.role))
        self.assertEqual(geometry(self.d),(self.layers,self.blocked))
        self.assertGreater(len(finish(self.d,self.layers,self.blocked)),780)

    def test_round_trip_native_table_shape_no_game_effects(self):
        raw=map_bytes(self.d,self.layers,1)
        obj=loads(raw)
        self.assertEqual((36,29),tuple(obj.attrs[k] for k in ("@width","@height")))
        self.assertEqual(({},[],False,False),tuple(obj.attrs[k] for k in
            ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")))
        self.assertEqual(len(obj.attrs["@data"].data),20+2*36*29*3)

    def test_no_new_owner_or_enabled_port_or_events(self):
        changes=(("reference_id",6031),("enabled_events",1),("key",KEY+"2"))
        for k,value in changes:
            with self.subTest(k=k):
                bad={**self.d,k:value}
                with self.assertRaises(ValueError):
                    geometry(bad)
        bad=copy.deepcopy(self.d)
        bad["ports"]["south"]["enabled"]=True
        with self.assertRaisesRegex(ValueError,"sealed"):
            geometry(bad)

    def test_reject_threshold_breaks(self):
        for p in ((17,28),(17,10)):
            with self.subTest(p=p):
                with self.assertRaisesRegex(ValueError,"threshold"):
                    finish(self.d,self.layers,self.blocked-{p})

    def test_no_west_fence_bypass_and_courts_remain_open(self):
        with self.assertRaisesRegex(ValueError,"bypass"):
            finish(self.d,self.layers,self.blocked-{(6,12)})
        with self.assertRaisesRegex(ValueError,"court"):
            finish(self.d,self.layers,self.blocked|{(8,15)})


if __name__ == "__main__":
    unittest.main()
