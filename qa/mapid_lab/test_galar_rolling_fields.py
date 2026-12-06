from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_rolling_fields import (
    EAST_CENTER, EAST_RING, GRASS, HERE, MARKS, MID, NEIGHBORS, PERIMETER_TILES,
    SEALED, WATER, actual_passage, geometry, validate_ids, wrap_map,
)


def read(name):
    return json.loads((HERE/name).read_bytes())


class RollingFields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read("galar_rolling_fields_layout.json")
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
        for mid in (MID, *(row[0] for row in NEIGHBORS)):
            bad=deepcopy(self.registry)
            bad["maps"]["duplicate"]={"id":mid,"owner":"other","state":"reserved"}
            with self.assertRaisesRegex(ValueError,"ambiguous reserved"):
                validate_ids(bad,self.candidate)

    def test_exact_reviewed_roles_and_serialization(self):
        cells,by=geometry(self.doc)
        p,t=self.palette(cells)
        dry,steps=actual_passage(cells,by,p,t)
        self.assertEqual((len(dry),steps),(1779,53))
        self.assertEqual((len(by["A"]),len(by["M"]),len(by["G"])),(308,98,120))
        self.assertEqual(sha256(wrap_map(cells,1)).hexdigest(),
                         "4d124de30ecb082e0b77dfd2e9deff7cdd1c75ac3782dd7b78b4919ef95ea463")
        self.assertTrue(set(map(tuple,MARKS.values())) <= dry)

    def test_no_early_transfer_at_any_neighbor(self):
        for name,(x,y) in SEALED.items():
            bad=deepcopy(self.doc)
            self.edit(bad,x,y,"P")
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"future borders must stay sealed"):
                geometry(bad)

    def test_primary_route_requires_no_tall_grass(self):
        bad=deepcopy(self.doc)
        for y in (20,21,22):
            self.edit(bad,32,y,"G")
        with self.assertRaisesRegex(ValueError,"without tall grass"):
            geometry(bad)

    def test_ring_keeps_clearing_inert(self):
        bad=deepcopy(self.doc)
        self.edit(bad,*min(EAST_RING),".")
        with self.assertRaisesRegex(ValueError,"reviewed grass ring"):
            geometry(bad)
        bad=deepcopy(self.doc)
        self.edit(bad,*min(EAST_CENTER),"B")
        with self.assertRaisesRegex(ValueError,"inert central ground"):
            geometry(bad)

    def test_miloch_cliff_blocks_dry_access(self):
        bad=deepcopy(self.doc)
        self.edit(bad,54,20,".")
        with self.assertRaisesRegex(ValueError,"unapproved dry-bank"):
            geometry(bad)

    def test_source_role_rejects_walkable_water_and_wrong_grass(self):
        cells,by=geometry(self.doc)
        p,t=self.palette(cells)
        p[WATER]=0
        with self.assertRaisesRegex(ValueError,"water is walkable"):
            actual_passage(cells,by,p,t)
        p,t=self.palette(cells)
        t[GRASS]=0
        with self.assertRaisesRegex(ValueError,"wrong Kanto terrain"):
            actual_passage(cells,by,p,t)


if __name__ == "__main__":
    unittest.main(verbosity=2)
