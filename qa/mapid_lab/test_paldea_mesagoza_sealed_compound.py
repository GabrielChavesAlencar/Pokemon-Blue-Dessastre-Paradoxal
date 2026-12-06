"""A04y gate topology before any Paldea city transitions are authorized."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_mesagoza_sealed_compound as ring


class SealedCityRing(unittest.TestCase):
    def setUp(self):
        read=lambda p:ring.cabo.json_read(ring.cabo.HERE/p)
        self.policy=read("paldea_mesagoza_sealed_compound.json")
        self.reg=read("extended_registry.json")
        self.catalog=read("paldea_lab_candidate.json")
        self.city=read("paldea_mesagoza_layout.json")
        self.south=read("paldea_area_one_layout.json")
        self.receipt=read("paldea_mesagoza_sealed_compound_receipt.json")

    def test_exact_reciprocal_caps_and_composition_receipt(self):
        ring.validate_contract(self.policy,self.reg,self.catalog,self.city)
        self.assertEqual({x["neighbor"]["id"] for x in self.policy["pairs"]},ring.IDS-{8002})
        for entry in self.policy["pairs"]:
            a,b=entry["city"],entry["neighbor"]
            self.assertEqual(a["toward"],b["retreat"])
            self.assertEqual(b["toward"],a["retreat"])
            self.assertNotEqual(a["approach"],a["cap"])
            self.assertNotEqual(b["approach"],b["cap"])
            self.assertEqual(entry["state"],"closed")
        self.assertEqual(self.receipt["maps"],sorted(ring.IDS))
        self.assertEqual(self.receipt["closed_reciprocal_pairs"],4)
        self.assertEqual(self.receipt["preserved_index_records"],221)
        self.assertEqual(self.receipt["candidate_index_records"],226)
        self.assertEqual(self.receipt["active_transfers"],0)
        print(ring.MARKER,"source_maps=5 closed_pairs=4 original_index=221 active_transfers=0")

    def test_no_promotion_or_alternate_gate_target(self):
        bad=deepcopy(self.policy)
        bad["pairs"][1]["state"]="open"
        bad["active_transfers"]=1
        with self.assertRaisesRegex(ValueError,"altered city gate"):
            ring.validate_contract(bad,self.reg,self.catalog,self.city)
        bad=deepcopy(self.policy)
        bad["pairs"][2]["neighbor"]["id"]=8013
        with self.assertRaisesRegex(ValueError,"altered city gate"):
            ring.validate_contract(bad,self.reg,self.catalog,self.city)
        bad=deepcopy(self.policy)
        bad["pairs"][0]["required_native_proof"]="nurse_healed_party"
        with self.assertRaisesRegex(ValueError,"altered city gate"):
            ring.validate_contract(bad,self.reg,self.catalog,self.city)

    def test_no_city_plan_rewrite_or_drifted_gate_pin(self):
        bad=deepcopy(self.city)
        bad["edges"][0]["approach"]=[27,42]
        with self.assertRaisesRegex(ValueError,"unreviewed boundary"):
            ring.validate_contract(self.policy,self.reg,self.catalog,bad)
        changed=deepcopy(self.policy)
        changed["source_map_sha256"]["8002"]="0"*64
        with self.assertRaisesRegex(ValueError,"altered city gate"):
            ring.validate_contract(changed,self.reg,self.catalog,self.city)

    def test_requires_cardinal_neighbor(self):
        with self.assertRaisesRegex(ValueError,"not adjacent"):
            ring.facing((0,0),(1,1))

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"actual Kanto source not made available in light CI")
    def test_actual_authorized_archive_composition(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        assert not any(os.path.lexists(root/f"Data/Map{n:03d}.rxdata") for n in ring.IDS)
        lookup=lambda path:ring.cabo.read(root,path)
        original=lookup(ring.INDEX)
        self.assertEqual(ring.proof(lookup,self.reg,self.catalog,self.city,self.south,self.policy), self.receipt)
        self.assertEqual(lookup(ring.INDEX),original)


if __name__=="__main__":
    unittest.main()
