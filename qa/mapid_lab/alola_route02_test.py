import unittest
from copy import deepcopy
from alola_route02 import check,geometry,load_plan
from alola_trainers_school import map_bytes
from server.ruby_marshal import loads


class Route02(unittest.TestCase):
    def setUp(self):
        self.p=load_plan()
        self.layers,self.walls,self.report=geometry(self.p)

    def test_marshal_and_roster_absent(self):
        self.assertEqual((2,0,0),tuple(self.report[k] for k in
            ("stair_rises","event_count","opened_ports")))
        obj=loads(map_bytes(self.p,self.layers,1))
        self.assertEqual((40,36,{},[],False),tuple(obj.attrs[k] for k in
            ("@width","@height","@events","@encounter_list","@autoplay_bgm")))

    def test_each_distinct_border_refuses_exit_and_motel_refuses_entry(self):
        for pt in ((13,35),(0,17),(39,27),(39,7),(22,0),(5,30)):
            with self.subTest(pt=pt):
                with self.assertRaisesRegex(ValueError,"cap|motel"):
                    check(self.p,self.layers,self.walls-{pt})

    def test_no_bypass_at_either_terrace(self):
        for top in (24,11):
            with self.subTest(top=top):
                with self.assertRaisesRegex(ValueError,"bypass"):
                    check(self.p,self.layers,self.walls-{(24,top),(24,top+1)})

    def test_no_new_id_or_guessed_berry_seam(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.p,"reference_id":6012})
        q=deepcopy(self.p)
        q["caps"]["berries_east"]=True
        with self.assertRaisesRegex(ValueError,"closed"):
            geometry(q)


if __name__=="__main__":
    unittest.main()
