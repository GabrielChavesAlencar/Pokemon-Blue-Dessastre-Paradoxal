from copy import deepcopy
from hashlib import sha256
import json
import unittest

import galar_postwick_pilot as p
from galar_route02_frontier import (
    CANDIDATE, PLAN, authentic_source_inputs, check_plan, check_sealed, layout_cells, model_source_order,
)


class Frontier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(n):
            return json.loads((p.HERE/n).read_bytes())
        cls.plan=read(PLAN.name)
        cls.wd=read("galar_wedgehurst_layout.json")
        cls.r2=read("galar_route02_layout.json")
        cls.record=read("galar_b02a_wedgehurst_route02_source_proof.json")
        shapes=layout_cells(cls.wd,cls.r2)
        cls.base={i:p.map_bytes(x[0],x[1],x[2],1) for i,x in shapes.items()}

    def test_exact_sealed_authored_endpoint_maps(self):
        result=check_sealed(self.plan,self.wd,self.r2,self.base)
        self.assertEqual(tuple(result["candidate_seam"]),CANDIDATE)
        self.assertEqual(sum(v["edge_cells_sealed"] for v in result["endpoints"].values()),90)
        self.assertEqual(result["open_edges"],0)
        self.assertEqual(result["event_or_map_files_written"],0)
        self.assertFalse(result["native_playtest"] or result["can_install"])
        for i,raw in self.base.items():
            exact=self.record["endpoints"][str(i)]
            self.assertTrue(exact["slots_verified"])
            self.assertEqual(sha256(raw).hexdigest(),exact["sealed_map_sha256"])

    def test_no_direct_route_1_shortcut(self):
        bad=deepcopy(self.plan)
        bad["candidate_seam"][0]=7011
        with self.assertRaises(ValueError):
            check_plan(bad)

    def test_bad_shift_or_active_plan_refused(self):
        for field in ("live_connection","runtime_provider","mount_ready"):
            bad=deepcopy(self.plan)
            bad[field]=True
            with self.assertRaises(ValueError):
                check_plan(bad)
        bad=deepcopy(self.plan)
        bad["candidate_seam"][-1]=9
        with self.assertRaises(ValueError):
            check_plan(bad)

    def test_no_map_with_one_cap_open_or_added_map(self):
        bad=dict(self.base)
        w,h,vals,*_=layout_cells(self.wd,self.r2)[7001]
        broken=list(vals)
        broken[19]=401
        bad[7001]=p.map_bytes(w,h,broken,1)
        with self.assertRaisesRegex(ValueError,"not exact sealed"):
            check_sealed(self.plan,self.wd,self.r2,bad)
        bad[7011]=bad[7001]
        with self.assertRaisesRegex(ValueError,"owned endpoints only"):
            check_sealed(self.plan,self.wd,self.r2,bad)

    def test_incomplete_and_wrong_events_are_never_sufficient(self):
        partner=("galar_first_partner_scene",7000,"partner_received")
        self.assertEqual(model_source_order([]),"source_predecessor_missing_closed")
        self.assertEqual(model_source_order([partner]),"source_predecessor_missing_closed")
        for lab in (("generic_pokedex",7024,"pokedex_received"),
                    ("sonia_lab_pokedex",1002,"pokedex_received"),
                    ("endorsement_received",7025,"letter"),
                    ("sonia_lab_pokedex",7024,"just_entered")):
            self.assertEqual(model_source_order([partner,lab]),"noncanonical_closed")

    def test_even_valid_source_transcript_cannot_release(self):
        partner=("galar_first_partner_scene",7000,"partner_received")
        lab=("sonia_lab_pokedex",7024,"pokedex_received")
        for good in ("tutorial_shown","tutorial_declined"):
            self.assertEqual(model_source_order([partner,lab,("center_orientation_resolved",7001,good)]),
                             "source_order_matches_but_no_native_receipts_closed")
        self.assertEqual(model_source_order([partner,lab,("center_orientation_resolved",7001,"skipped_event")]),"noncanonical_closed")
        self.assertEqual(model_source_order([lab,partner,("center_orientation_resolved",7001,"tutorial_declined")]),"noncanonical_closed")


if __name__=="__main__":
    unittest.main(verbosity=2)
