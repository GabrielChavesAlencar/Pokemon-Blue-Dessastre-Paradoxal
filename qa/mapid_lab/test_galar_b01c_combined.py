"""Verify simultaneous four-map overlay semantics without running any game."""
from copy import deepcopy
import unittest
import galar_b01c_combined as g


class Combined(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = g.docs()
        cls.layout = g.c.layouts()
        cls.fixture,_ = g.c.fixtures(cls.layout)
        cls.base = {mid:g.p.map_bytes(*cls.fixture[mid][:3],cls.fixture[mid][-1]) for mid in g.IDS}

    def test_four_maps_two_records_two_inert_actions(self):
        out,actions,result = g.project(*self.plan,self.layout,self.base)
        self.assertEqual(tuple(out),g.IDS)
        self.assertEqual(result["candidate_records"],g.RECORDS)
        self.assertEqual(result["same_corridor_intent"],[7000,7011,7001,7023,7001,7011,7000])
        self.assertEqual(result["closed_caps"],5)
        self.assertEqual([(r["from"],r["command"][1]) for r in actions],[(7001,7023),(7023,7001)])
        self.assertFalse(result["station_events_active"] or result["production_links"] or result["windows_native"])
        self.assertEqual(out[7023],self.base[7023])
        changed = set()
        for mid,proof in result["maps"].items():
            self.assertEqual(g.sha(self.base[mid]),proof["before"])
            self.assertEqual(g.sha(out[mid]),proof["after"])
            changed.update((mid,*point) for point in proof["changed_xyz"])
            source,dest = [g.p.loads(raw).attrs for raw in (self.base[mid],out[mid])]
            _,old = g.p.table_values(source["@data"])
            _,new = g.p.table_values(dest["@data"])
            self.assertEqual(sum(x != y for x,y in zip(old,new,strict=True)),len(proof["changed_xyz"]))
            self.assertEqual(dest["@events"],{})
            self.assertEqual(dest["@encounter_list"],[])
        self.assertEqual(changed,g.EXPECTED_EDITS)

    def test_reject_if_either_seam_added_an_extra_outlet(self):
        clauses = tuple(deepcopy(d) for d in self.plan)
        clauses[1]["keep_closed"] = []
        with self.assertRaisesRegex(ValueError,"out-of-scope"):
            g.project(*clauses,self.layout,self.base)
        clauses = tuple(deepcopy(d) for d in self.plan)
        clauses[2]["endpoints"][0]["cap"] = [14,25]  # overwrite the first pair's Route 1 tile
        with self.assertRaisesRegex(ValueError,"out-of-scope"):
            g.project(*clauses,self.layout,self.base)

    def test_reject_history_services_or_foreign_map(self):
        for key in ("shops","train","starter_story","saves","enabled_in_product"):
            clauses = tuple(deepcopy(d) for d in self.plan)
            clauses[0][key] = True
            with self.assertRaisesRegex(ValueError,"fixture leaks"):
                g.project(*clauses,self.layout,self.base)
        with self.assertRaisesRegex(ValueError,"missing or foreign"):
            g.project(*self.plan,self.layout,{**self.base,7021:self.base[7023]})

    def test_reject_wrong_authored_hall_even_if_both_seams_still_match(self):
        bad = dict(self.base)
        w,h,cells,*_ = self.fixture[7023]
        cells = list(cells)
        blocked_layer = w*h+14+3*w
        self.assertNotEqual(cells[blocked_layer],0)
        cells[blocked_layer] = 0
        bad[7023] = g.p.map_bytes(w,h,cells,2)
        with self.assertRaisesRegex(ValueError,"sealed base differs"):
            g.project(*self.plan,self.layout,bad)


if __name__ == "__main__":
    unittest.main()
