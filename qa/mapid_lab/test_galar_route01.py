"""Route 1 structure only. No product install, third-party assets, or player save."""
from copy import deepcopy
import json
import unittest

import galar_route01 as r


class Route01(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((r.HERE / "galar_route01_layout.json").read_bytes())
        cls.reg = json.loads((r.HERE / "extended_registry.json").read_bytes())
        cls.candidate = json.loads((r.HERE / "galar_lab_candidate.json").read_bytes())

    def test_galar_owns_three_distinct_ids(self):
        r.validate_ids(self.reg,self.candidate)
        bad = deepcopy(self.reg)
        bad["maps"]["galar:bad_duplicate"] = {"id":7011}
        with self.assertRaisesRegex(ValueError,"collision for 7011"):
            r.validate_ids(bad,self.candidate)

    def test_guided_path_avoids_grass_and_reaches_both_caps(self):
        doc = deepcopy(self.doc)
        w,h,tiles,path,grass,border = r.layout_cells(doc)
        self.assertEqual((w,h),(30,26))
        self.assertGreater(len(path),70)
        self.assertGreater(len(grass),140)
        self.assertFalse((path & grass) or (path & border))
        self.assertTrue(all(tuple(p["cap"]) in border for p in r.PORTS.values()))
        doc["rows"][10] = doc["rows"][10].replace("PPP","GGG")
        with self.assertRaisesRegex(ValueError,"must reach both approaches"):
            r.layout_cells(doc)

    def test_sprite_layers_survive_serialization_without_events(self):
        w,h,cells,path,grass,border = r.layout_cells(self.doc)
        raw = r.map_bytes(w,h,cells,1)
        m = r.loads(raw)
        self.assertEqual(m.name,"RPG::Map")
        self.assertEqual(r.table_values(m.attrs["@data"]),((3,w,h,3),tuple(cells)))
        self.assertFalse(m.attrs["@autoplay_bgm"] or m.attrs["@autoplay_bgs"])
        self.assertEqual(m.attrs["@events"],{})
        self.assertEqual(m.attrs["@encounter_list"],[])
        flags = [0]*4400
        for t in r.PERIMETER_TILES:
            flags[t] = 15
        for t in (390,391):  # conservative first visit: no path relies on grass
            flags[t] = 15
        allowed = r.dry_cells(w,h,cells,flags)
        self.assertTrue(path <= allowed)
        self.assertFalse(allowed & (border | grass))


if __name__ == "__main__":
    unittest.main()
