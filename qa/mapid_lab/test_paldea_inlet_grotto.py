"""Linux source checks for Inlet Grotto. Optional exact Kanto palette check."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_inlet_grotto as gruta


class InletGrotto(unittest.TestCase):
    def setUp(self):
        self.doc=gruta.json_read(gruta.HERE/"paldea_inlet_grotto_layout.json")
        self.reg=gruta.json_read(gruta.HERE/"extended_registry.json")
        self.candidate=gruta.json_read(gruta.HERE/"paldea_lab_candidate.json")
        self.layers=gruta.terrain(self.doc)
        # Static motif model only; production-format staging still requires
        # the exact checked Outside tileset with its own collision masks.
        blocked={gruta.POOL,gruta.SOLID,*gruta.ROCK}
        self.model=[15 if idx in blocked else 0 for idx in range(4400)]

    def test_confirmed_reservations_only(self):
        gruta.own_slot(self.reg,self.candidate)
        ambiguous=deepcopy(self.reg)
        ambiguous["maps"][gruta.KEY]["id"]=8028
        with self.assertRaisesRegex(ValueError,"duplicate MapID"):
            gruta.own_slot(ambiguous,self.candidate)

    def test_three_closed_chambers_and_ten_landmarks(self):
        self.assertEqual(gruta.verify_static(self.doc,self.layers,self.model),
                         {"lower":109,"middle":138,"upper":69})
        self.assertEqual(len(self.doc["landmarks"]),10)
        self.assertEqual(self.layers[0].count(gruta.POOL),12)

    def test_open_rock_wall_fails_closed(self):
        damaged=deepcopy(self.layers)
        x,y=self.doc["story_walls"][0]["cap"]
        damaged[1][x+y*self.doc["width"]]=0
        with self.assertRaisesRegex(ValueError,"sealed story chambers leak"):
            gruta.verify_static(self.doc,damaged,self.model)

    def test_binary_format_without_story_side_effects(self):
        raw=gruta.pack(self.doc,1,self.layers)
        self.assertEqual(raw,gruta.pack(self.doc,1,self.layers))
        map_object=gruta.loads(raw)
        self.assertEqual(map_object.name,"RPG::Map")
        self.assertEqual((map_object.attrs["@width"],map_object.attrs["@height"]),(36,29))
        self.assertEqual(map_object.attrs["@events"],{})
        self.assertEqual(map_object.attrs["@encounter_list"],[])

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official FRLG extraction not provided")
    def test_real_kanto_palette(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        files,receipt=gruta.prepare(lambda name:gruta.read(root,name),"source",self.doc,self.reg,self.candidate)
        self.assertEqual(set(files),{"Data/Map8029.rxdata","Data/MapInfos.rxdata"})
        self.assertEqual(receipt["terrain_cells_per_fixture"],{"lower":109,"middle":138,"upper":69})
        self.assertEqual(receipt["warps"],0)
        self.assertFalse(receipt["native_gameplay_tested"])


if __name__=="__main__":
    unittest.main()
