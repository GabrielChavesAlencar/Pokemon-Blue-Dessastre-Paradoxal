from copy import deepcopy
import json
import unittest

from alola_iki_ceremony_approach import PLAN, check_approach, replay
from alola_iki_stage import GRASS, cells, plans


class TestIkiCeremonyApproach(unittest.TestCase):
    def setUp(self):
        self.layout,_=plans()
        self.terrain=cells(self.layout)
        self.plan=json.loads(PLAN.read_text(encoding="utf-8"))

    def test_walk_existing_plaza_without_actor_positions_or_export(self):
        before=(deepcopy(self.plan),deepcopy(self.layout),deepcopy(self.terrain))
        got=check_approach(self.plan,self.layout,self.terrain)
        self.assertEqual(got,replay())
        self.assertEqual(got,{"map_id":6000,"approach_steps":19,"wood_cells":24,
                              "canonical_3d_coordinates":False,"event_positions":0,
                              "opened_ports":0,"native":False,"installed":False})
        self.assertEqual(before,(self.plan,self.layout,self.terrain))

    def test_other_map_port_actor_data_or_wrong_orientation_rejected(self):
        for change in ({"map_id":6010},{"owner":"alola:usum:mahalo_trail"},
                       {"closed_route_from":"route_01"}, {"presentation_facing":"south"},
                       {"actors":{"KUKUI":[14,9]}}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                check_approach({**self.plan,**change},self.layout,self.terrain)

    def test_teleport_center_cut_and_out_of_map_arrival_refused(self):
        route=self.plan["route"]
        cuts=[route[:4]+route[-1:],[[14,0]]+route, route[:4]+[[14,y] for y in range(5,12)]+route[-1:]]
        for cut in cuts:
            with self.subTest(route=cut),self.assertRaises(ValueError):
                check_approach({**self.plan,"route":cut},self.layout,self.terrain)

    def test_grass_replacement_wood_drift_or_opened_rim_refused(self):
        w,_=self.layout["size"]
        for x,y,operation in ((10,9,"dirt"),(14,8,"board"),(14,0,"rim")):
            layers,blocked=deepcopy(self.terrain)
            if operation=="rim":blocked.remove((x,y))
            else:layers[0][y*w+x]=GRASS
            with self.subTest(cell=(x,y)),self.assertRaises(ValueError):
                check_approach(self.plan,self.layout,(layers,blocked))
