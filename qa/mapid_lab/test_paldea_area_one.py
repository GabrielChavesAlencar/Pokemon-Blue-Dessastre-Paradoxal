"""Structural and optional actual Kanto-table tests for the sealed valley."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_area_one as area


class AreaOne(unittest.TestCase):
    def setUp(self):
        self.doc=area.cabo.json_read(area.cabo.HERE/"paldea_area_one_layout.json")
        self.reg=area.cabo.json_read(area.cabo.HERE/"extended_registry.json")
        self.catalog=area.cabo.json_read(area.cabo.HERE/"paldea_lab_candidate.json")
        self.layers=area.terrain(self.doc)
        blocks={area.WATER,1184,1185,1178}
        for stamp in area.STAMPS.values():
            blocks.update(a for row in stamp for a in row if not 1960<=a<=1964)
        self.mask=[15 if n in blocks else 0 for n in range(4400)]

    def test_owned_reserved_inputs_and_present_graph(self):
        area.ownership(self.reg,self.catalog)
        self.assertEqual(area.verify(self.doc,self.layers,self.mask),
                         {"lower_cells":873,"upper_cells":1345,"bridge_tiles":9})
        self.assertEqual(len(self.doc["edges"]),6)

    def test_reject_cutting_an_unreviewed_los_platos_shortcut(self):
        altered=deepcopy(self.layers)
        for y in (28,29):
            altered[1][10+y*self.doc["width"]]=0
        with self.assertRaisesRegex(ValueError,"bypasses Los Platos"):
            area.verify(self.doc,altered,self.mask)

    def test_reject_circumventing_the_sole_bridge(self):
        altered=deepcopy(self.layers)
        for y in (40,41,42):
            altered[0][2+y*self.doc["width"]]=385
        with self.assertRaisesRegex(ValueError,"bypasses the nominated bridge"):
            area.verify(self.doc,altered,self.mask)

    def test_no_events_and_verified_reference_caps(self):
        raw=area.cabo.pack(self.doc,1,self.layers)
        self.assertEqual(raw,area.cabo.pack(self.doc,1,self.layers))
        self.assertFalse(area.cabo.loads(raw).attrs["@events"])
        bad=deepcopy(self.doc)
        bad["edges"][1]["target"]="paldea:sv:mesagoza"
        with self.assertRaisesRegex(ValueError,"unreviewed or open Area One exit"):
            area.verify(bad,self.layers,self.mask)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_real_palette_preserves_foreign_index(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve()
        files,p=area.prepare(lambda rel:area.cabo.read(root,rel),"source",self.doc,self.reg,self.catalog)
        self.assertEqual(set(files),{"Data/Map8012.rxdata","Data/MapInfos.rxdata"})
        self.assertEqual(p["map_sha256"],"4193f2da006d8e75637568c2b47090e5fe70c9e2523afe86dd059dc29fcf8fd0")
        self.assertEqual(p["old_index_preserved"],221)
        self.assertEqual(p["warps"],0)


if __name__=="__main__":
    unittest.main()
