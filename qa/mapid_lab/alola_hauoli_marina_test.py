import copy
import json
import unittest

from alola_hauoli_beachfront import geometry as beach_geo,load_plan as beach_plan
from alola_hauoli_marina import HERE, check, geometry, load_plan
from alola_hauoli_shopping import geometry as shopping_geo,load_plan as shopping_plan
from alola_hauoli_city_slices import audit


class SealedMarina(unittest.TestCase):
    def setUp(self):
        self.layout=load_plan()
        self.layers,self.blocked,self.census=geometry(self.layout)

    def test_no_boat_service_or_water_access(self):
        self.assertEqual((190,6,3,0,0),tuple(self.census[k] for k in
                         ("sea_cells","ramp_cells","sealed_caps","vessels","events")))

    def test_road_and_terminal_and_shore_refused(self):
        probes=[((34,0),"boundary"),((13,11),"terminal"),((31,25),"sea edge"),((31,26),"sea edge")]
        for pt,label in probes:
            with self.subTest(pt=pt):
                with self.assertRaisesRegex(ValueError,label):
                    check(self.layout,self.layers,self.blocked-{pt})
        with self.assertRaisesRegex(ValueError,"bypassed"):
            check(self.layout,self.layers,self.blocked-{(33,15),(33,16)})

    def test_boat_field_or_ferry_service_refused(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            geometry({**self.layout,"vessel_image":"any"})
        other=copy.deepcopy(self.layout)
        other["ports"]["terminal"]=True
        with self.assertRaisesRegex(ValueError,"services"):
            geometry(other)

    def test_single_city_two_draft_seams_no_allocation(self):
        proposal=json.loads((HERE/"alola_hauoli_city_slices_plan.json").read_text(encoding="utf8"))
        docs={k:(d,b(d)[1]) for k,d,b in (
            ("beachfront",beach_plan(),beach_geo),("shopping",shopping_plan(),shopping_geo),
            ("marina",self.layout,geometry))}
        self.assertEqual((3,1,1,0),tuple(audit(proposal,docs)[k] for k in
                         ("detached_slices","street_alignments_readonly","unmapped_civic_links","added_mapids")))
        with self.assertRaisesRegex(ValueError,"identities"):
            audit({**proposal,"referenced_ids":[6001,6094]},docs)
        bad=copy.deepcopy(proposal)
        bad["internal"][0]["right"]["offset"]=[48,26]
        with self.assertRaisesRegex(ValueError,"align"):
            audit(bad,docs)
        bad=copy.deepcopy(proposal)
        bad["internal"][1]["state"]="opened"
        with self.assertRaisesRegex(ValueError,"activated"):
            audit(bad,docs)


if __name__=="__main__":
    unittest.main()
