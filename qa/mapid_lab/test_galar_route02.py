from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_route02 import (
    GRASS, HERE, ID, MARKER, SIZE, STONE, WATER, PERIMETER_TILES, PNG_SHA,
    actual_passage, geometry, loads, map_bytes, validate_ids,
)

def read(p):
    return json.loads((HERE/p).read_bytes())


class Route2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read("galar_route02_layout.json")
        cls.receipt=read("galar_route02_source_roles.json")
        cls.registry=read("extended_registry.json")
        cls.candidate=read("galar_lab_candidate.json")

    def atlas_columns(self):
        # Numeric projection of read-only authenticated exact source roles,
        # not full donor bytes, a fabricated game, or a native test.
        roles=self.receipt["roles"]
        size=1+max(map(int,roles))
        cols=[[0]*size for _ in range(3)]
        for t,v in roles.items():
            for i,x in enumerate(v):
                cols[i][int(t)]=x
        return cols

    def test_exact_registry_only(self):
        validate_ids(self.registry,self.candidate)
        bad=deepcopy(self.registry)
        bad["maps"]["galar:swsh:professor_magnolia_home"]["state"]="occupied"
        with self.assertRaisesRegex(ValueError,"future identity 7025"):
            validate_ids(bad,self.candidate)
        bad=deepcopy(self.candidate)
        row=next(r for r in bad["maps"] if r["id"]==ID)
        row["id"]=7013
        with self.assertRaises(ValueError):
            validate_ids(self.registry,bad)

    def test_actual_recorded_palette_roles_produce_exact_layout_hash(self):
        cells,by=geometry(self.doc)
        p,_,t=self.atlas_columns()
        self.assertEqual(set(map(int,self.receipt["roles"])),(set(cells)-{0})|PERIMETER_TILES)
        actual=actual_passage(cells,by,p,t)
        receipt=self.receipt["receipt"]
        self.assertEqual(len(actual),1209)
        self.assertEqual(len(by["G"]),receipt["grass"])
        self.assertEqual(len(by["W"]),receipt["lake"])
        self.assertEqual(len(by["H"]),receipt["stone_bridge"])
        self.assertEqual(receipt["marker"],MARKER)
        self.assertFalse(receipt["native"] or receipt["integrated"])
        self.assertEqual(PNG_SHA,self.receipt["atlas_sha256"])
        raw=map_bytes(*SIZE,cells,self.receipt["palette_slot_of_source"])
        self.assertEqual(sha256(raw).hexdigest(),receipt["map_sha256"])
        world=loads(raw).attrs
        self.assertEqual(world["@events"],{})
        self.assertEqual(world["@encounter_list"],[])

    def test_shore_island_and_house_are_closed_from_ground(self):
        cells,by=geometry(self.doc)
        p,_,t=self.atlas_columns()
        land=actual_passage(cells,by,p,t)
        self.assertTrue(all(not land&by[g] for g in "OIMFWB"))
        self.assertTrue(set([(8,40),(42,12),(42,21)])<=land)

    def test_source_water_tag_and_discouraged_bypass(self):
        cells,by=geometry(self.doc)
        p,_,t=self.atlas_columns()
        p[WATER]=0
        with self.assertRaisesRegex(ValueError,"role passability"):
            actual_passage(cells,by,p,t)
        p[WATER]=15
        t[WATER]=0
        with self.assertRaisesRegex(ValueError,"role passability"):
            actual_passage(cells,by,p,t)

    def test_closes_bridge_if_passage_does_not_match(self):
        cells,by=geometry(self.doc)
        p,_,t=self.atlas_columns()
        p[STONE]=15
        with self.assertRaisesRegex(ValueError,"atlas passage"):
            actual_passage(cells,by,p,t)

    def test_high_grass_semantics(self):
        cells,by=geometry(self.doc)
        p,_,t=self.atlas_columns()
        t[GRASS]=0
        with self.assertRaisesRegex(ValueError,"role passability"):
            actual_passage(cells,by,p,t)

    def test_refuse_second_dry_crossing(self):
        bad=deepcopy(self.doc)
        row=bad["rows"][32]
        bad["rows"][32]=row[:22]+"....."+row[27:]
        with self.assertRaisesRegex(ValueError,"bypasses"):
            geometry(bad)

    def test_refuse_unsealing_future_links(self):
        for x,y in ((8,41),(42,11)):
            bad=deepcopy(self.doc)
            row=bad["rows"][y]
            bad["rows"][y]=row[:x]+"."+row[x+1:]
            with self.assertRaisesRegex(ValueError,"no longer fully sealed"):
                geometry(bad)


if __name__=="__main__":
    unittest.main(verbosity=2)
