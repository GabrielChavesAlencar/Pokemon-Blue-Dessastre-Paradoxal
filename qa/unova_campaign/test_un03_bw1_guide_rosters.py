import json
import unittest
from un03_bw1_guide_rosters import PATH, audit_guide

class GuideRosterTests(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads(PATH.read_text(encoding="utf-8"))

    def test_expected_nine_variants_with_no_native_claim(self):
        result=audit_guide(self.doc)
        self.assertEqual(result["bw1_guide"]["encounter_variants"],9)
        self.assertFalse(result["bw1_guide"]["full_movesets_verified"])
        self.assertTrue(result["route_3_cheren_unmodified"])

    def test_rejects_sequel_or_native_claim(self):
        self.doc["version"]="B2W2"
        with self.assertRaises((ValueError,AssertionError)):
            audit_guide(self.doc)
        self.doc["version"]="BW1_WHITE"
        self.doc["native_ready"]=True
        with self.assertRaises((ValueError,AssertionError)):
            audit_guide(self.doc)

    def test_rejects_wrong_gym_ace(self):
        self.doc["first_gym"]["by_starter"]["SNIVY"]["ace"]="PANSAGE"
        with self.assertRaises((ValueError,AssertionError)):
            audit_guide(self.doc)

    def test_rejects_wrong_rival_version(self):
        self.doc["route2_bianca"]["partner_by_starter"]["TEPIG"]="OSHAWOTT"
        with self.assertRaises((ValueError,AssertionError)):
            audit_guide(self.doc)

    def test_rejects_school_route_3_merge(self):
        self.doc["school_cheren"]["route"]="UNOVA_ROUTE_03"
        with self.assertRaises((ValueError,AssertionError)):
            audit_guide(self.doc)

    def test_rejects_claim_of_full_movesets(self):
        self.doc["unresolved"].remove("full_movesets")
        with self.assertRaises((ValueError,AssertionError)):
            audit_guide(self.doc)
