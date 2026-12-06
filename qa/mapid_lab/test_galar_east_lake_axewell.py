from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_east_lake_axewell import (
    GRASS, ISLAND, PAVERS, HERE, MARKS, MID, NEIGHBORS, PERIMETER_TILES,
    SEALED, WATER, actual_passage, geometry, validate_ids, wrap_map,
)


def read(name):
    return json.loads((HERE/name).read_bytes())


class EastLakeAxewell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read("galar_east_lake_axewell_layout.json")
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
        public,steps=actual_passage(cells,by,p,t)
        self.assertEqual((len(public),steps),(948,40))
        self.assertEqual((len(by["I"]),len(by["Q"]),len(by["G"])),(48,43,60))
        self.assertEqual((len(by["A"]),len(by["M"])),(814,182))
        self.assertFalse(public & ISLAND)
        self.assertEqual(sha256(wrap_map(cells,1)).hexdigest(),
                         "89bf0e5ec86a91ad70ed9150cb807c38cfc42cf6171c92e71ffff3a44077bcea")

    def test_all_four_transfer_caps_sealed(self):
        for name,(x,y) in SEALED.items():
            bad=deepcopy(self.doc)
            self.edit(bad,x,y,"P")
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"future connections"):
                geometry(bad)

    def test_missing_stone_foot_refused(self):
        bad=deepcopy(self.doc)
        self.edit(bad,*MARKS["motostoke_stair_foot"],"P")
        with self.assertRaisesRegex(ValueError,"missing stone foot"):
            geometry(bad)

    def test_absence_of_road_at_isthmus_refused(self):
        bad=deepcopy(self.doc)
        for x in range(36,40):
            self.edit(bad,x,21,"G")
        with self.assertRaisesRegex(ValueError,"without grass"):
            geometry(bad)

    def test_refuse_new_shore_path_from_island(self):
        bad=deepcopy(self.doc)
        self.edit(bad,13,20,".")
        with self.assertRaisesRegex(ValueError,"encircled by water"):
            geometry(bad)

    def test_palette_for_paving_grass_and_water(self):
        cells,by=geometry(self.doc)
        p,t=self.palette(cells)
        p[PAVERS]=15
        with self.assertRaisesRegex(ValueError,"passage disagrees"):
            actual_passage(cells,by,p,t)
        p,t=self.palette(cells)
        t[GRASS]=0
        with self.assertRaisesRegex(ValueError,"wrong Kanto palette"):
            actual_passage(cells,by,p,t)
        p,t=self.palette(cells)
        p[WATER]=0
        with self.assertRaisesRegex(ValueError,"walkable water"):
            actual_passage(cells,by,p,t)


if __name__ == "__main__":
    unittest.main(verbosity=2)
