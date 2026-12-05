import unittest
from copy import deepcopy
from alola_hauoli_cemetery import check,geometry,load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class Cemetery(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_memorial_rows_and_no_events_encounters_or_bgm(self):
        self.assertEqual((6,19,0,0),tuple(self.report[k] for k in
            ("memorial_rows","stone_markers","event_count","opened_ports")))
        obj=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((34,28,{},[],False),tuple(obj.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_west_and_other_rim_refuse_travel(self):
        for pt in ((0,19),(33,14),(16,0),(16,27)):
            with self.subTest(pt=pt):
                with self.assertRaisesRegex(ValueError,"cap"):
                    check(self.p,self.layers,self.walls-{pt})

    def test_no_stone_collision_escape_or_capture_patch(self):
        with self.assertRaisesRegex(ValueError,"memorial stone"):
            check(self.p,self.layers,self.walls-{(8,5)})
        ground=list(self.layers[0])
        ground[1+19*34]=390
        with self.assertRaisesRegex(ValueError,"capture patch"):
            check(self.p,(ground,*self.layers[1:]),self.walls)

    def test_no_new_id_or_activated_behavior(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6032})
        for q in ({**self.p,"enabled_events":1},{**self.p,"caps":{"route2_west":True}}):
            with self.assertRaisesRegex(ValueError,"closed"):
                geometry(q)


if __name__=="__main__":
    unittest.main()
