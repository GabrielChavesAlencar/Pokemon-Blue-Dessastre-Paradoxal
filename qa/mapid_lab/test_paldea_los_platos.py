"""MapID 8001 source-only geometry and graph checks."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_los_platos as town


class LosPlatos(unittest.TestCase):
    def setUp(self):
        self.doc=town.cabo.json_read(town.cabo.HERE/"paldea_los_platos_layout.json")
        self.reg=town.cabo.json_read(town.cabo.HERE/"extended_registry.json")
        self.candidate=town.cabo.json_read(town.cabo.HERE/"paldea_lab_candidate.json")
        self.planes=town.terrain(self.doc)
        blocked={town.POOL,1184,1185,1178}
        for stamp in town.STAMPS.values():
            blocked.update(t for row in stamp for t in row if not 1960<=t<=1964)
        self.model=[15 if i in blocked else 0 for i in range(4400)]

    def test_los_platos_owned_and_area_one_not_mesagoza_link(self):
        town.own_slot(self.reg,self.candidate)
        mutated=deepcopy(self.doc)
        mutated["edges"][1]["target"]="paldea:sv:mesagoza"
        with self.assertRaisesRegex(ValueError,"direct Mesagoza bypass"):
            town.walk(mutated,self.planes,self.model)

    def test_803_static_cells_3_closed_exits_open_air_service_fronts(self):
        self.assertEqual(town.walk(self.doc,self.planes,self.model),803)
        self.assertEqual({edge["target"] for edge in self.doc["edges"]},{town.AREA})
        n={row["name"] for row in self.doc["stamps"]}
        self.assertIn("center",n)
        self.assertIn("food_cart",n)
        self.assertNotIn("npc_house",n)
        self.assertEqual(len(self.doc["edges"]),3)

    def test_legacy_format_no_events_or_actual_service(self):
        raw=town.cabo.pack(self.doc,1,self.planes)
        self.assertEqual(raw,town.cabo.pack(self.doc,1,self.planes))
        self.assertEqual(town.cabo.loads(raw).attrs["@events"],{})
        self.assertEqual(town.cabo.loads(raw).attrs["@encounter_list"],[])

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official FRLG extraction not provided")
    def test_checked_real_palette(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve()
        files,p=town.prepare(lambda name:town.cabo.read(root,name),"source",self.doc,self.reg,self.candidate)
        self.assertEqual(p["map_sha256"],"f857d45c5f651695c726df7014827842b3bf98d1887741bbc1d9d14bd877b8d0")
        self.assertEqual(p["walkable_cells_static"],803)
        self.assertEqual(p["actual_services"],0)
        self.assertEqual(set(files),{"Data/Map8001.rxdata","Data/MapInfos.rxdata"})


if __name__=="__main__":
    unittest.main()
