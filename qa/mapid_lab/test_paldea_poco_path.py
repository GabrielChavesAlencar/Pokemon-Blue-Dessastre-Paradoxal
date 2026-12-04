"""Poco Path source QA, without opening the engine or requiring private assets."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_poco_path as route
from paldea_cabo_poco import read


class PocoPath(unittest.TestCase):
    def setUp(self):
        self.doc=route.json_read(route.HERE/"paldea_poco_path_layout.json")
        self.registry=route.json_read(route.HERE/"extended_registry.json")
        self.candidate=route.json_read(route.HERE/"paldea_lab_candidate.json")
        self.planes=route.terrain(self.doc)
        # Static fixture, not engine or palette proof. The exact Kanto table is
        # required independently before accepting an rxdata payload.
        blockers={96,1184,1185,1178}
        for stamp in route.PATTERNS.values():
            blockers.update(t for row in stamp for t in row if not 1960<=t<=1964)
        self.model=[15 if i in blockers else 0 for i in range(4400)]

    def test_owned_id_and_unchanged_neighbors(self):
        route.own_slot(self.registry,self.candidate)
        other=deepcopy(self.registry)
        other["maps"][route.KEY]["id"]=8000
        with self.assertRaisesRegex(ValueError,"duplicate MapID"):
            route.own_slot(other,self.candidate)

    def test_walks_all_reference_landmarks_and_keeps_three_edges_sealed(self):
        self.assertEqual(856,route.verify_walk(self.doc,self.planes,self.model))
        self.assertEqual(180,self.planes[0].count(route.SEA))
        self.assertEqual({e["target_key"] for e in self.doc["edges"]},
            {"paldea:sv:cabo_poco","paldea:sv:province_01","paldea:sv:inlet_grotto"})

    def test_missing_cap_does_not_pass(self):
        altered=deepcopy(self.planes)
        x,y=self.doc["edges"][0]["blocked"]
        altered[1][x+self.doc["width"]*y]=0
        with self.assertRaisesRegex(ValueError,"escaped the closed terrain"):
            route.verify_walk(self.doc,altered,self.model)

    def test_fresh_rxdata_deterministic_and_no_warps_or_encounters(self):
        raw=route.pack(self.doc,1,self.planes)
        self.assertEqual(raw,route.pack(self.doc,1,self.planes))
        obj=route.loads(raw)
        self.assertEqual((obj.name, obj.attrs["@width"],obj.attrs["@height"]),("RPG::Map",42,32))
        self.assertEqual(obj.attrs["@events"],{})
        self.assertEqual(obj.attrs["@encounter_list"],[])

    @unittest.skipUnless(os.environ.get("BLUE_PALDEA_FRLG_ROOT"),"official FRLG extraction not provided")
    def test_exact_official_palette(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        files,proof=route.prepare(lambda n: read(root,n),"source",self.doc,self.registry,self.candidate)
        self.assertEqual(set(files),{"Data/Map8028.rxdata","Data/MapInfos.rxdata"})
        self.assertEqual(proof["walkable_cells_static"],856)
        self.assertFalse(proof["native_gameplay_tested"])
        self.assertEqual(proof["functional_transfers"],0)


if __name__=="__main__":
    unittest.main()
