"""A04v sealed Area Two terrain and regression controls."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_area_two as area


class AreaTwo(unittest.TestCase):
    def setUp(self):
        self.registry = area.cabo.json_read(area.cabo.HERE/"extended_registry.json")
        self.catalog = area.cabo.json_read(area.cabo.HERE/"paldea_lab_candidate.json")
        self.receipt = area.cabo.json_read(area.cabo.HERE/"paldea_area_two_palette_receipt.json")
        self.planes = area.geometry()
        self.passage = [15] * 4400
        self.priority = [0] * 4400
        for k, v in self.receipt["passage"].items():
            self.passage[int(k)] = v
        for k, v in self.receipt["passable_overlay_priorities"].items():
            self.priority[int(k)] = v

    def test_exact_palette_subset_topology_and_real_format(self):
        area.ownership(self.registry, self.catalog)
        used = {tile for plane in self.planes for tile in plane if tile}
        self.assertEqual(used, {int(i) for i in self.receipt["passage"]})
        self.assertEqual(area.cabo.TABLE_HASHES["@passages"], self.receipt["passages_table_sha256"])
        self.assertEqual(area.cabo.TABLE_HASHES["@priorities"], self.receipt["priorities_table_sha256"])
        self.assertEqual(area.verify(self.planes,self.passage,self.priority),1747)
        map_bytes = area.cabo.pack({"width":area.W,"height":area.H}, self.receipt["palette_id"], self.planes)
        self.assertEqual(area.cabo.sha(map_bytes), self.receipt["proof"]["map_sha256"])
        obj = area.cabo.loads(map_bytes).attrs
        self.assertEqual(obj["@events"], {})
        self.assertEqual(obj["@encounter_list"], [])
        self.assertFalse(obj["@autoplay_bgm"])
        self.assertFalse(obj["@autoplay_bgs"])
        self.assertEqual(self.receipt["proof"]["transfers"],0)
        print(area.MARKER, "map=8013 static_cells=1747 retained_source_index_entries=221 caps=2 active_transfers=0")

    def test_refuses_foreign_reservation(self):
        bad = deepcopy(self.catalog)
        next(row for row in bad["maps"] if row["key"] == area.KEY)["state"] = "occupied"
        with self.assertRaisesRegex(ValueError,"reservation changed"):
            area.ownership(self.registry,bad)

    def test_refuses_unsealed_east_gate(self):
        bad = deepcopy(self.planes)
        x,y = area.ENDS["mesagoza_west_gate"][1]
        bad[1][x+y*area.W] = 0
        with self.assertRaisesRegex(ValueError,"unsealed cap"):
            area.verify(bad,self.passage,self.priority)

    def test_refuses_passable_ground_level_roof_decoration(self):
        bad = self.priority[:]
        bad[1960] = 0
        with self.assertRaisesRegex(ValueError,"landmark footprint"):
            area.verify(self.planes,self.passage,bad)

    def test_refuses_cut_landmark_or_walk_through_orchard(self):
        bad = deepcopy(self.planes)
        x,y = area.LANDMARKS["watchtower_foot"]
        bad[1][x+y*area.W] = area.STONE
        with self.assertRaisesRegex(ValueError,"watchtower_foot"):
            area.verify(bad,self.passage,self.priority)
        bad = deepcopy(self.planes)
        x,y = area.ORCHARDS[0]
        bad[1][x+y*area.W] = 0
        bad[2][x+y*area.W] = 0
        with self.assertRaisesRegex(ValueError,"landmark footprint"):
            area.verify(bad,self.passage,self.priority)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"actual palette not made available in light CI")
    def test_real_pinned_source_optional(self):
        root = Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        physical = root/area.MAP
        self.assertFalse(physical.exists() or physical.is_symlink())
        lookup = lambda rel: area.cabo.read(root,rel)
        files, proof = area.prepare(lookup,"source",self.registry,self.catalog)
        self.assertEqual(set(files),{area.MAP,area.INDEX})
        self.assertEqual(proof,self.receipt["proof"])
        self.assertEqual(lookup(area.INDEX),(root/area.INDEX).read_bytes())


if __name__=="__main__":
    unittest.main()
