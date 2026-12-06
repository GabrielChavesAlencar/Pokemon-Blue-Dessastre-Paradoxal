from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_motostoke import (
    HERE, MARKS, MID, PERIMETER_TILES, RAMP,
    SEALED, WATER, actual_passage, geometry, validate_ids, wrap_map,
)


def read(name):
    return json.loads((HERE/name).read_bytes())


class Motostoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read("galar_motostoke_layout.json")
        cls.registry = read("extended_registry.json")
        cls.candidate = read("galar_lab_candidate.json")
        cls.roles = read("galar_route02_source_roles.json")["roles"]

    def palette(self,cells):
        used=(set(cells)-{0}) | PERIMETER_TILES
        self.assertLessEqual(used,set(map(int,self.roles)))
        p,t=([0]*(max(used)+1) for _ in range(2))
        for i in used:
            p[i],_,t[i]=self.roles[str(i)]
        return p,t

    def edit(self, doc, x, y, glyph):
        row=doc["rows"][y]
        doc["rows"][y]=row[:x]+glyph+row[x+1:]

    def test_existing_reservations(self):
        validate_ids(self.registry,self.candidate)
        for mid in (MID,7013,7028):
            bad=deepcopy(self.registry)
            bad["maps"]["duplicate"]={"id":mid,"owner":"other","state":"reserved"}
            with self.assertRaisesRegex(ValueError,"ambiguous reserved"):
                validate_ids(bad,self.candidate)

    def test_exact_cast_two_tiers_and_serialization(self):
        cells,by=geometry(self.doc)
        p,t=self.palette(cells)
        lower,upper,steps=actual_passage(cells,by,p,t)
        self.assertEqual((len(lower),len(upper),steps),(876,371,33))
        self.assertFalse(lower&upper)
        self.assertEqual((len(by["W"]),len(by["F"])),(421,235))
        self.assertEqual(sha256(wrap_map(cells,1)).hexdigest(),
                         "42ffb8a36de271bda8919c283ee1e847a13e89faa18e69ac5ed45d57118f96ee")

    def test_no_transfer_or_lift_or_door_opens(self):
        for key,(x,y) in SEALED.items():
            bad=deepcopy(self.doc)
            self.edit(bad,x,y,"L")
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"sealed|nominal door"):
                geometry(bad)

    def test_unreviewed_bypass_cannot_merge_tiers(self):
        bad=deepcopy(self.doc)
        self.edit(bad,46,10,"L")
        with self.assertRaisesRegex(ValueError,"two separate dry components"):
            geometry(bad)

    def test_sole_first_visit_axis_has_no_detour_requirement(self):
        bad=deepcopy(self.doc)
        for x in range(49,58):
            self.edit(bad,x,18,"B")
        with self.assertRaisesRegex(ValueError,"cannot require the optional lower west"):
            geometry(bad)

    def test_canal_cannot_be_replaced_with_unreviewed_floor(self):
        bad=deepcopy(self.doc)
        for y in range(22,37):
            self.edit(bad,20,y,"L")
        with self.assertRaisesRegex(ValueError,"canal must remain connected"):
            geometry(bad)

    def test_canal_and_landing_roles_not_mutable(self):
        cells,by=geometry(self.doc)
        p,t=self.palette(cells)
        p[WATER]=0
        with self.assertRaisesRegex(ValueError,"walkable canal"):
            actual_passage(cells,by,p,t)
        p,t=self.palette(cells)
        p[RAMP]=15
        with self.assertRaisesRegex(ValueError,"two separate dry components"):
            actual_passage(cells,by,p,t)


if __name__ == "__main__":
    unittest.main(verbosity=2)
