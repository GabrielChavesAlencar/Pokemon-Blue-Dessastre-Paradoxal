import unittest
from copy import deepcopy
from pathlib import Path
import os

import paldea_area_three as east
import paldea_area_two as west


class AreaThree(unittest.TestCase):
    def setUp(self):
        self.raw = east.cabo.json_read(east.cabo.HERE/"paldea_area_three_palette_receipt.json")
        self.reg = east.cabo.json_read(east.cabo.HERE/"extended_registry.json")
        self.catalog = east.cabo.json_read(east.cabo.HERE/"paldea_lab_candidate.json")
        self.maps = east.geometry()
        self.passage = [15] * 4400
        self.priority = [0] * 4400
        for n,val in self.raw["passage"].items():
            self.passage[int(n)] = val
        for n,val in self.raw["passable_overlay_priorities"].items():
            self.priority[int(n)] = val

    def test_verified_table_subset_rxdata_and_no_active_events(self):
        east.own(self.reg,self.catalog)
        self.assertEqual({tile for p in self.maps for tile in p if tile},
                         {int(tile) for tile in self.raw["passage"]})
        self.assertEqual(east.cabo.TABLE_HASHES["@passages"], self.raw["passages_table_sha256"])
        self.assertEqual(east.cabo.TABLE_HASHES["@priorities"], self.raw["priorities_table_sha256"])
        cells=east.verify(self.maps,self.passage,self.priority)
        self.assertEqual(cells,1913)
        data=east.cabo.pack({"width":east.W,"height":east.H}, self.raw["palette_id"], self.maps)
        self.assertEqual(east.cabo.sha(data),self.raw["proof"]["map_sha256"])
        obj=east.cabo.loads(data).attrs
        self.assertEqual((obj["@events"],obj["@encounter_list"],obj["@autoplay_bgm"],obj["@autoplay_bgs"]),
                         ({},[],False,False))
        print(east.EMARK,"map=8014 static_cells=1913 gaps=5,5 caps=2 active_transfers=0")

    def test_never_overwrite_western_project_or_other_reservation(self):
        west.ownership(self.reg,self.catalog)
        bad=deepcopy(self.reg)
        value=bad["maps"][east.KEY]
        value["id"]=west.ID
        with self.assertRaisesRegex(ValueError,"duplicate MapID"):
            east.own(bad,self.catalog)
        self.assertEqual((west.ID,east.ID),(8013,8014))

    def test_no_eastern_route_escape(self):
        edit=deepcopy(self.maps)
        edit[1][59+25*east.W]=0
        with self.assertRaisesRegex(ValueError,"unsealed Area Three cap"):
            east.verify(edit,self.passage,self.priority)

    def test_narrows_not_optional_and_no_hidden_second_gap(self):
        edit=deepcopy(self.maps)
        edit[1][20+8*east.W]=0
        with self.assertRaisesRegex(ValueError,"only dry gap"):
            east.verify(edit,self.passage,self.priority)
        edit=deepcopy(self.maps)
        for y in east.NARROWS[42]:
            edit[1][42+y*east.W]=east.STONE
        with self.assertRaisesRegex(ValueError,"missing dry round trip"):
            east.verify(edit,self.passage,self.priority)

    def test_no_ground_level_tower_roof(self):
        edit=self.priority[:]
        edit[1960]=0
        with self.assertRaisesRegex(ValueError,"facade would provide"):
            east.verify(self.maps,self.passage,edit)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"actual palette not made available in light CI")
    def test_real_source_compose_west_and_east_without_foreign_index_changes(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        for path in (west.MAP,east.MAP):
            assert not os.path.lexists(root/path)
        lookup=lambda p:east.cabo.read(root,p)
        original=east.cabo.loads(lookup(east.INDEX))
        a,_=west.prepare(lookup,"source",self.reg,self.catalog)
        b,receipt=east.prepare(lambda p:a[p] if p in a else lookup(p),"source",self.reg,self.catalog)
        result=east.cabo.loads(b[east.INDEX])
        self.assertEqual(set(result)-set(original),{west.ID,east.ID})
        self.assertTrue(all(result[k]==v for k,v in original.items()))
        self.assertEqual(receipt["preserved_index_entries"],222)
        self.assertEqual(receipt["map_sha256"],self.raw["proof"]["map_sha256"])
        self.assertEqual(east.cabo.loads(lookup(east.INDEX)),original)


if __name__=="__main__":
    unittest.main()
