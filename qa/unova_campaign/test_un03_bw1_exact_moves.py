import json
import unittest
from un03_bw1_exact_moves import PATH, audit

class ExactMoveTests(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads(PATH.read_bytes())
    def test_nine_exact_variants(self):
        self.assertEqual(audit(self.doc)["bw1_exact_rosters"],9)
    def test_dont_pad_leader_moves(self):
        self.doc["rows"][0]["party"][0]["moves"].extend(["ODORSLEUTH","HELPINGHAND"])
        with self.assertRaises(ValueError):
            audit(self.doc)
    def test_school_and_route3_distinct(self):
        row=next(r for r in self.doc["rows"] if r["battle"]=="CHEREN_SCHOOL")
        row["source_trainer_id"]=56
        with self.assertRaises(ValueError):
            audit(self.doc)
    def test_no_native_claim(self):
        self.doc["native_ready"]=True
        with self.assertRaises(ValueError):
            audit(self.doc)
