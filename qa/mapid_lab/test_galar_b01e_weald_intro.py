from copy import deepcopy
import unittest
import galar_b01e_weald_intro as intro

DATA = [
 {"beat":"entry_at_east","map_id":7022,"source":"test_fixture"},
 {"beat":"grass_initial","map_id":7022,"source":"test_fixture","species":"SKWOVET","level":2},
 {"beat":"cross_bridge","map_id":7022,"source":"test_fixture"},
 {"beat":"grass_past_bridge","map_id":7022,"source":"test_fixture","species":"ROOKIDEE","level":2},
 {"beat":"first_cry","map_id":7022,"source":"test_fixture"},
 {"beat":"grass_later","map_id":7022,"source":"test_fixture","species":"SKWOVET","level":3},
 {"beat":"second_cry","map_id":7022,"source":"test_fixture"},
 {"beat":"fog_apparition","map_id":7022,"source":"test_fixture","turns":3,"reward":False,
  "successful_capture":False,"discharged_by":"fog"},
 {"beat":"leon_rescue","map_id":7022,"source":"test_fixture"},
 {"beat":"postwick_return","map_id":7000,"source":"test_fixture"},
]


class WealdIntroTest(unittest.TestCase):
    def test_source_ids_and_sealed_geometry(self):
        self.assertEqual(intro.read_only_check(intro.spec()),10)
        for field,value in (("active_events",1),("active_warps",1),("ids",{"weald":7035})):
            with self.subTest(field=field),self.assertRaises(ValueError):
                intro.read_only_check(dict(intro.spec(),**{field:value}))

    def test_positive_and_missing_authority(self):
        self.assertEqual(intro.fixture_trace(intro.PREFIX,DATA),intro.NEXT)
        for requests in (intro.PREFIX[:-1],("starter_received_once",),("other_region_battle",),
                         tuple(reversed(intro.PREFIX))):
            self.assertIsNone(intro.fixture_trace(requests,DATA))

    def test_refuse_out_of_order_wrong_species_duplicate_or_wrong_destination(self):
        for a,b in ((1,3),(4,5),(7,8),(8,9)):
            d = deepcopy(DATA)
            d[a],d[b] = d[b],d[a]
            self.assertIsNone(intro.fixture_trace(intro.PREFIX,d))
        for i,field,value in ((3,"species","SKWOVET"),(5,"level",2),(7,"turns",2),
                             (7,"reward",True),(7,"successful_capture",True),
                             (7,"discharged_by","victory"),(9,"map_id",7012)):
            d = deepcopy(DATA)
            d[i][field] = value
            self.assertIsNone(intro.fixture_trace(intro.PREFIX,d))
        self.assertIsNone(intro.fixture_trace(intro.PREFIX,[*DATA,DATA[-1]]))
