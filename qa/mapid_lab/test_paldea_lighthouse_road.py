"""Regression on recorded real Kanto passage nibbles: no art, assets or runtime needed."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

import paldea_lighthouse_road as route


class LighthouseRoad(unittest.TestCase):
    def setUp(self):
        self.d=route.kanto.json_read(route.kanto.HERE/"paldea_lighthouse_road.json")
        self.receipt=route.kanto.json_read(route.kanto.HERE/"paldea_lighthouse_road_receipt.json")
        self.layouts=route.read_docs()
        self.world=route.grids(self.layouts)
        used={v for g in self.world.values() for l in g.layers for v in l if v}
        self.p=[0]*4400
        vals={int(a):b for a,b in self.receipt["used_passage_nibbles"].items()}
        self.assertEqual(used,vals.keys())
        self.assertTrue(all(type(v) is int and 0<=v<16 for v in vals.values()))
        for i,v in vals.items():
            self.p[i]=v

    def test_all_four_exact_terrain_digests_and_six_dry_paths(self):
        self.assertEqual(self.receipt["archive_sha256"],
            "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683")
        self.assertEqual(self.receipt["passage_table_sha256"],route.kanto.TABLE_HASHES["@passages"])
        self.assertEqual(self.receipt["prior_index_count"],221)
        expected={
            8001:"abf45916be87f24980caccee9d57ccedb114674d2f2af9a3fa94b148fdd59427",
            8012:"4193f2da006d8e75637568c2b47090e5fe70c9e2523afe86dd059dc29fcf8fd0",
            8028:"0948dacc84e045c51882b0f94f3f0d81807618384e7b90d64276de7774ea8484",
            8030:"d4015b4d166dd985311cdd4f81e710864b1a166de5b326d380bc2ff13103df63",
        }
        self.assertEqual(expected,{int(i):v for i,v in self.receipt["map_sha256"].items()})
        for i,g in self.world.items():
            raw=route.kanto.pack(self.layouts[i],self.receipt["slot"],g.layers)
            self.assertEqual(sha256(raw).hexdigest(),expected[i])
            self.assertEqual(route.kanto.loads(raw).attrs["@events"],{})
        proof=route.verify(self.d,self.layouts,self.world,self.p)
        self.assertEqual(json.loads(json.dumps(proof)),self.receipt["proof"])
        self.assertEqual(proof["immutable_caps"],6)
        self.assertEqual(proof["active_transfers"],0)
        self.assertFalse(proof["installed"])
        self.assertEqual(sum(v["steps"] for v in proof["walks"].values()),110)
        self.assertEqual(sum(v["return_steps"] for v in proof["walks"].values()),110)
        print(route.MARKER,json.dumps({"physical_segments":6,"dry_steps_each_way":110,
                 "sealed_caps":6,"prior_index_count":221,"installed":False,"events":0}))

    def test_no_direct_skip_to_province_or_rooftop(self):
        for pair in (["path_north","province_south"],["path_north","ladder_top"]):
            d=deepcopy(self.d)
            d["gate_pairs"]["poco_farol_south"]=pair
            with self.assertRaisesRegex(ValueError,"shortcut"):
                route.verify(d,self.layouts,self.world,self.p)

    def test_prologues_cannot_be_bypassed_by_weakening_a_gate(self):
        for key in route.GATES:
            d=deepcopy(self.d)
            d["conditions"][key].pop(0)
            with self.assertRaisesRegex(ValueError,"changed gate"):
                route.verify(d,self.layouts,self.world,self.p)

    def test_each_existing_cap_must_stay_apparently_and_physically_closed(self):
        for _,(i,_,_,(x,y)) in route.ROLE.items():
            with self.subTest(i=i,x=x,y=y):
                g=deepcopy(self.world)
                g[i].layers[2][x+y*g[i].width]=385
                with self.assertRaisesRegex(ValueError,"cap no longer"):
                    route.verify(self.d,self.layouts,g,self.p)

    def test_los_platos_is_not_relabelled_to_mesagoza(self):
        d=deepcopy(self.d)
        d["prior_A04_south_pair"]=["province_south","mesagoza"]
        with self.assertRaisesRegex(ValueError,"changed gate"):
            route.verify(d,self.layouts,self.world,self.p)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"archive not materialized in CI")
    def test_reextract_from_authorized_source(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        actual=route.exact_palette_proof(lambda p:route.kanto.read(root,p),self.d,self.layouts)
        expected={k:v for k,v in self.receipt.items() if k!="archive_sha256"}
        self.assertEqual(json.loads(json.dumps(actual)),expected)


if __name__=="__main__":
    unittest.main()
