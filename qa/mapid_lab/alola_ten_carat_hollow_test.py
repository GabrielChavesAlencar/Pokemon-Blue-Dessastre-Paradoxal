import unittest
from alola_ten_carat_hollow import check,geometry,load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class FarthestHollow(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_shelf_retains_own_component_no_runtime_activity(self):
        self.assertEqual((42,6,0,0),tuple(self.report[k] for k in
            ("isolated_shelf","stair_cells","opened_ports","events")))
        o=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((40,31,{},[],False),tuple(o.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_does_not_open_shelf_ledge_or_cave(self):
        for cut,msg in (({(0,24)},"border"),({(31,13),(32,13)},"shelf"),({(20,11),(20,12)},"overrun")):
            with self.subTest(cut=cut):
                with self.assertRaisesRegex(ValueError,msg):
                    check(self.p,self.layers,self.walls-cut)

    def test_no_adoption_or_events(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6031})
        with self.assertRaisesRegex(ValueError,"sealed"):
            geometry({**self.p,"events":1})


if __name__=="__main__":
    unittest.main()
