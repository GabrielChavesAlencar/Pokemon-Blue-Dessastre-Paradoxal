from copy import deepcopy
from hashlib import sha256
import json
import unittest

import galar_sonia_lab as s


def read(name):
    return json.loads((s.p.HERE/name).read_bytes())


class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read("galar_sonia_lab_layout.json")
        cls.record=read("galar_sonia_lab_source_roles.json")
        cls.registry=read("extended_registry.json")
        cls.candidate=read("galar_lab_candidate.json")

    def flags(self):
        roles=self.record["roles"]
        result=[0]*(1+max(map(int,roles)))
        for i,entry in roles.items():
            result[int(i)]=entry[0]
        return result

    def test_existing_reservation_only(self):
        s.validate_ids(self.registry,self.candidate)
        d=deepcopy(self.registry)
        d["maps"][s.KEY]["state"]="occupied"
        with self.assertRaisesRegex(ValueError,"ID 7024"):
            s.validate_ids(d,self.candidate)

    def test_prefab_matches_read_only_source_hash_and_exact_passage(self):
        cells,dry,hard=s.passage(self.doc,self.flags())
        rec=self.record["receipt"]
        self.assertEqual(len(dry),389)
        self.assertEqual(len(hard),315)
        self.assertEqual(set(map(int,self.record["roles"])),set(cells)-{0})
        blob=s.p.map_bytes(*s.SIZE,cells,rec["palette_id_at_review"])
        self.assertEqual(sha256(blob).hexdigest(),rec["map_sha256"])
        m=s.p.loads(blob).attrs
        self.assertEqual(m["@events"],{})
        self.assertEqual(m["@encounter_list"],[])
        self.assertFalse(rec["native"] or rec["integrated"] or rec["level_1_to_level_2"])

    def test_exact_all_marks_reachable_but_no_higher_level_or_exit(self):
        _,dry,hard=s.shape(self.doc)
        self.assertEqual(s.p.reachable(tuple(s.LANDMARKS["vestibule"]),dry),dry)
        self.assertTrue({tuple(v) for v in s.SEALED.values()}<=hard)
        self.assertFalse({tuple(v) for v in s.SEALED.values()}&dry)

    def change(self,x,y,c):
        d=deepcopy(self.doc)
        row=d["rows"][y]
        d["rows"][y]=row[:x]+c+row[x+1:]
        return d

    def test_sealed_wall_and_gallery_cannot_open(self):
        for x,y in ((15,21),(15,2)):
            with self.assertRaisesRegex(ValueError,"shell or upper gallery"):
                s.shape(self.change(x,y,"."))

    def test_smaller_table_or_replaced_shelf_rejected(self):
        for x,y in ((14,10),(24,6),(4,7),(12,8)):
            with self.assertRaisesRegex(ValueError,"missing or displaced"):
                s.shape(self.change(x,y,"."))

    def test_stair_passage_atlas_mismatch_rejected(self):
        flags=self.flags()
        flags[1256]=0
        with self.assertRaisesRegex(ValueError,"collision differs"):
            s.passage(self.doc,flags)

    def test_cannot_claim_full_source_layout_or_assign_new_id(self):
        for col,wrong in (("presentation","faithful_1_to_1"),("id",7124)):
            d=deepcopy(self.doc)
            d[col]=wrong
            with self.assertRaisesRegex(ValueError,"visual scope"):
                s.shape(d)


if __name__=="__main__":
    unittest.main(verbosity=2)
