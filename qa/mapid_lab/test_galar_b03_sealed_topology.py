from copy import deepcopy
import unittest

from galar_b03_sealed_topology import read, read_candidates, report


class SealedGalarB03(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=read("galar_b03_sealed_topology.json")
        cls.fixtures=read_candidates()
        cls.reg=read("extended_registry.json")
        cls.candidate=read("galar_lab_candidate.json")

    def audit(self,plan=None,fixtures=None,reg=None):
        return report(self.plan if plan is None else plan,
                      self.fixtures if fixtures is None else fixtures,
                      self.reg if reg is None else reg,self.candidate)

    def edit(self,doc,x,y,glyph):
        row=doc["rows"][y]
        doc["rows"][y]=row[:x]+glyph+row[x+1:]

    def test_four_real_candidate_maps_and_eight_sealed_sides(self):
        r=self.audit()
        self.assertEqual(r["audited_maps"],[7013,7026,7014,7003])
        self.assertEqual((r["paired_interfaces"],r["sealed_sides"],r["isolated_cliff_cells"]),(4,8,43))
        self.assertEqual(r["contiguous_internals_only"],{"R03_road":64,"Mine_main":47,
                         "Mine_cliff_branch":41,"R04_road":43,"Turffield_west_view":49,
                         "Turffield_stadium_plaza":28})
        self.assertEqual(r["production_links"]+r["game_files_written"]+r["new_reservations"],0)
        self.assertFalse(r["native"] or r["integrated"] or r["guards_implemented"])

    def test_single_npc_marker_cannot_be_used_as_story_security(self):
        self.assertEqual(self.audit()["narrative_guards_required_by_bypass"],
                         {"Mine_north_avoiding_one_Bede_tile":47,"R04_north_avoiding_one_Milo_tile":43,
                          "Turffield_plaza_avoiding_Sonia_view":28})

    def test_refuse_activation(self):
        plan=deepcopy(self.plan)
        plan["production_edges"]=1
        with self.assertRaisesRegex(ValueError,"scope"):
            self.audit(plan=plan)

    def test_wrong_cliff_or_opposite_facing_refused(self):
        for k,value in (("stand",[19,1]),("face","south")):
            plan=deepcopy(self.plan)
            plan["interfaces"][-1]["endpoints"][1][k]=value
            with self.subTest(key=k),self.assertRaisesRegex(ValueError,"scope"):
                self.audit(plan=plan)

    def test_detect_new_port_even_with_original_plan(self):
        new=deepcopy(self.fixtures)
        self.edit(new[7026][0],37,0,"P")
        with self.assertRaisesRegex(ValueError,"mouths"):
            self.audit(fixtures=new)

    def test_detect_bytes_changed_away_from_endpoints(self):
        new=deepcopy(self.fixtures)
        self.edit(new[7003][0],10,13,"P")
        # Either its dry model or its exact authored bytes must fail closed.
        with self.assertRaisesRegex(ValueError,"approach|green candidate"):
            self.audit(fixtures=new)

    def test_detect_wrong_caves_roles(self):
        new=deepcopy(self.fixtures)
        new[7026][1]["539"][0]=15
        with self.assertRaisesRegex(ValueError,"tile roles"):
            self.audit(fixtures=new)

    def test_detect_cross_region_or_mine_two_conflict(self):
        for mid in (7026,7027):
            reg=deepcopy(self.reg)
            reg["maps"]["not_galar"]={"id":mid,"owner":"other","state":"reserved"}
            with self.subTest(mid=mid),self.assertRaisesRegex(ValueError,"reserved"):
                self.audit(reg=reg)


if __name__=="__main__":
    unittest.main(verbosity=2)
