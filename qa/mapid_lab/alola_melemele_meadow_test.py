import unittest
from alola_melemele_meadow import FLOWER,check,geometry,load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class MelemeleMeadow(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_neutral_flowers_are_decoration_not_a_runtime_feature(self):
        self.assertEqual((3,2,0,0), (len(self.p["patches"]),self.report["terraces"],
                         self.report["opened_ports"],self.report["event_count"]))
        self.assertGreater(self.report["neutral_flower_cells"],30)
        obj=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((42,30,{},[],False),tuple(obj.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_flower_on_capture_grass_or_substituted_potted_flower_rejected(self):
        ground,decor,high=(list(l) for l in self.layers)
        position=decor.index(FLOWER)
        previous=ground[position]
        ground[position]=390
        with self.assertRaisesRegex(ValueError,"neutral short grass"):
            check(self.p,(ground,decor,high),self.walls)
        ground[position]=previous
        decor[position]=1341
        with self.assertRaisesRegex(ValueError,"flower must be decorative"):
            check(self.p,(ground,decor,high),self.walls)

    def test_caps_and_terraces_refuse_shortcut(self):
        for opened,msg in (({(0,16)},"cap"),({(41,14)},"cap"),({(17,9),(17,10)},"bypass")):
            with self.subTest(opened=opened):
                with self.assertRaisesRegex(ValueError,msg):
                    check(self.p,self.layers,self.walls-opened)

    def test_no_event_port_or_new_map_id(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6037})
        for edit in ({"effects":1},{"caps":{**self.p["caps"],"route3":True}}):
            with self.assertRaisesRegex(ValueError,"sealed"):
                geometry({**self.p,**edit})


if __name__=="__main__":
    unittest.main()
