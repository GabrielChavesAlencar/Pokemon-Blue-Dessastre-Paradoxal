import unittest
from alola_outskirts_school_approach import check,geometry,load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class OutskirtsSchoolApproach(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_westward_course_and_no_runtime_effects(self):
        self.assertEqual((6010,6030,0,2,0,0),tuple(self.report[k] for k in
             ("ref_id","school_peer_id","new_numeric_ids","caps_kept_closed","opened_ports","event_count")))
        attrs=loads(map_bytes(self.p,self.layers,1)).attrs
        self.assertEqual((38,26,{},[],False),tuple(attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_protected_school_and_center_caps(self):
        for pt,label in (((0,15),"border"),((26,11),"Center")):
            with self.subTest(pt=pt):
                with self.assertRaisesRegex(ValueError,label):
                    check(self.p,self.layers,self.walls-{pt})

    def test_cannot_claim_6030_or_open_effects(self):
        with self.assertRaisesRegex(ValueError,"role"):
            geometry({**self.p,"reference_id":6030})
        for override in ({"effects":1},{"ports":{**self.p["ports"],"school_courtyard":True}}):
            with self.assertRaisesRegex(ValueError,"sealed"):
                geometry({**self.p,**override})


if __name__=="__main__":
    unittest.main()
