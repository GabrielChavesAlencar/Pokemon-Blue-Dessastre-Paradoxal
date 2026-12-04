from copy import deepcopy
import json
import unittest

from galar_route02_encounter_catalog import DATA,LAYOUT,decode,source_catalog,zone_rows


class EncounterCatalog(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(DATA.read_bytes())
        self.layout=json.loads(LAYOUT.read_bytes())

    def test_editions_and_galarian_form(self):
        p=source_catalog(self.data)
        self.assertIn(["SEEDOT",0,20],p["main_hidden"]["sword"])
        self.assertIn(["LOTAD",0,20],p["main_hidden"]["shield"])
        self.assertIn(["ZIGZAGOON",1,2],p["main_visible"]["sword"])
        self.assertEqual([x[2] for x in p["shore_fishing"]["shield"] if x[0]=="MAGIKARP"],[50,9])
        self.assertEqual(sum(x[2] for x in p["shore_curry"]["sword"]),9999)

    def test_projected_masks_use_exact_authored_cells(self):
        masks=zone_rows(self.layout)
        main=[z for z in masks if z["zone"].startswith("main_grass_")]
        self.assertEqual(sum(z["area"] for z in main),181)
        self.assertEqual(sum(z["area"] for z in masks if z["zone"] in ("north_lake_water","south_channel")),564)
        self.assertTrue(all(not z["spawn_enabled"] for z in masks))
        map_cells={z["zone"]:decode(z["spans"]) for z in masks}
        self.assertFalse(any((24,23) in x or (42,21) in x or (8,40) in x for x in map_cells.values()))
        self.assertIn((12,9),map_cells["lake_island"])
        self.assertIn((3,5),map_cells["northwest_shore"])
        self.assertTrue(all(z["profiles"]==[] for z in masks if z["zone"] in ("lake_island","south_channel")))

    def test_cannot_enable_or_invent_weather(self):
        d=deepcopy(self.data)
        d["spawns_active"]=True
        with self.assertRaisesRegex(ValueError,"promoted"):
            source_catalog(d)
        d=deepcopy(self.data)
        d["profiles"]["main_hidden"]["weather_condition"]="rain"
        with self.assertRaisesRegex(ValueError,"invented"):
            source_catalog(d)

    def test_cannot_mix_editions(self):
        self.data["profiles"]["shore_hidden"]["sword"][2][0]="LOTAD"
        with self.assertRaisesRegex(ValueError,"mixed version"):
            source_catalog(self.data)

    def test_false_wanderer_coordinates(self):
        self.data["wanderers"][2]["coordinates"]=[12,9]
        with self.assertRaisesRegex(ValueError,"guessed coordinates"):
            source_catalog(self.data)

    def test_distribution_can_not_drift_even_if_sum_unchanged(self):
        for edition in ("sword","shield"):
            self.data["profiles"]["main_visible"][edition][0][2]-=1
            self.data["profiles"]["main_visible"][edition][1][2]+=1
        with self.assertRaisesRegex(ValueError,"cross-checked data drifted"):
            source_catalog(self.data)

    def test_rectangles_reject_bad_bounds_and_overlap(self):
        for spans in ([(0,-1,2)],[(42,1,2)],[(0,3,2)],[(1,0,5),(1,4,7)]):
            with self.assertRaisesRegex(ValueError,"overlapping or out-of-bounds"):
                decode(spans)

    def test_no_enabling_sealed_island_by_semantic_remap(self):
        self.data["profiles"]["lake_water"]["binding"]="lake_island"
        with self.assertRaisesRegex(ValueError,"cross-checked data drifted"):
            source_catalog(self.data)


if __name__=="__main__":
    unittest.main(verbosity=2)
