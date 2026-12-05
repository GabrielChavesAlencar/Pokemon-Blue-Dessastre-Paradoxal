import unittest
from copy import deepcopy
from alola_hauoli_civic import check, geometry, load_plan
from alola_hauoli_single_id_schematic import inputs, pack


class CivicStreet(unittest.TestCase):
    def setUp(self):
        self.d=load_plan()
        self.layers,self.blocked,self.report=geometry(self.d)

    def test_facade_order_and_no_orientation_or_ports(self):
        self.assertEqual((3,0,0),tuple(self.report[k] for k in ("facades","opened_ports","events")))
        with self.assertRaisesRegex(ValueError,"orientation"):
            geometry({**self.d,"source_orientation":"verified_west"})
        with self.assertRaisesRegex(ValueError,"closed"):
            geometry({**self.d,"event_count":1})

    def test_closed_thresholds(self):
        for cap,x in [((45,7),"outer"),((0,21),"outer"),((34,13),"facility")]:
            with self.subTest(cap=cap):
                with self.assertRaisesRegex(ValueError,x):
                    check(self.d,self.layers,self.blocked-{cap})

    def test_single_id_with_no_open_paths_or_partial_allocation(self):
        d,parts,prior=inputs()
        _,__,report=pack(d,parts,prior)
        self.assertEqual((4,6,2,0),tuple(report[k] for k in
                         ("detached_slices","isolated_floor_components","unresolved_civic_seams","added_mapids")))
        for invalid in ({**d,"reference_ids":[6001,6094]},{**d,"allow_export":True}):
            with self.assertRaisesRegex(ValueError,"activation"):
                pack(invalid,parts,prior)
        bad=deepcopy(d)
        bad["offsets"]["civic"]=[0,37]
        with self.assertRaisesRegex(ValueError,"overlap"):
            pack(bad,parts,prior)
        broken=dict(parts)
        sample,grid,walls=broken["shopping"]
        broken["shopping"]=(sample,grid,walls-{(0,11)})
        with self.assertRaisesRegex(ValueError,"leaky edge"):
            pack(d,broken,prior)


if __name__=="__main__":
    unittest.main()
