"""Static scope, exact outdoor palette summary and authored Artazon topology."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_artazon as town


class ArtazonSource(unittest.TestCase):
    def setUp(self):
        get=lambda p:town.cabo.json_read(town.cabo.HERE/p)
        self.receipt=get("paldea_artazon_palette_receipt.json")
        self.registry=get("extended_registry.json")
        self.catalog=get("paldea_lab_candidate.json")
        self.planes=town.geometry()
        self.mask=[15]*4400
        self.priority=[0]*4400
        for key,value in self.receipt["passage"].items():
            self.mask[int(key)]=value
        for key,value in self.receipt["priority"].items():
            self.priority[int(key)]=value

    def test_exact_palette_summary_dry_routes_closed_and_no_services(self):
        town.own(self.registry,self.catalog)
        self.assertEqual({i for p in self.planes for i in p if i},{int(i) for i in self.receipt["passage"]})
        self.assertEqual(town.cabo.TABLE_HASHES,self.receipt["table_sha256"])
        self.assertEqual(town.audit(self.planes,self.mask,self.priority),1855)
        paper=town.cabo.pack({"width":town.W,"height":town.H},self.receipt["palette_id"],self.planes)
        self.assertEqual(town.cabo.sha(paper),self.receipt["proof"]["map_sha256"])
        obj=town.cabo.loads(paper).attrs
        self.assertEqual((obj["@events"],obj["@encounter_list"],obj["@autoplay_bgm"],obj["@autoplay_bgs"]),
                         ({},[],False,False))
        self.assertEqual(tuple(town.ENDS),("south_province_three_west",))
        print(town.MARK,"map=8004 static_cells=1855 landmarks=7 caps=1 active_transfers=0")

    def test_reject_open_canyon_cap(self):
        a=deepcopy(self.planes)
        x,y=town.ENDS["south_province_three_west"][1]
        a[1][x+y*town.W]=0
        with self.assertRaisesRegex(ValueError,"unsealed Artazon edge"):
            town.audit(a,self.mask,self.priority)

    def test_reject_closing_real_center_pose(self):
        data=deepcopy(self.planes)
        x,y=town.MARKS["west_center_front"]
        data[1][x+y*town.W]=town.STONE
        with self.assertRaisesRegex(ValueError,"west_center_front"):
            town.audit(data,self.mask,self.priority)

    def test_reject_interactable_ground_roof(self):
        p=self.priority[:]
        p[1960]=0
        with self.assertRaisesRegex(ValueError,"ground-level building overlay"):
            town.audit(self.planes,self.mask,p)

    def test_reject_garden_fence_breach(self):
        planes=deepcopy(self.planes)
        x,y=43,30
        planes[1][x+y*town.W]=0
        with self.assertRaisesRegex(ValueError,"garden border unlocked"):
            town.audit(planes,self.mask,self.priority)

    def test_reject_any_reassignment_of_neighbor(self):
        other=deepcopy(self.catalog)
        next(e for e in other["maps"] if e["key"]==town.area.KEY)["state"]="occupied"
        with self.assertRaisesRegex(ValueError,"unreviewed reservation"):
            town.own(self.registry,other)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"actual palette not made available in light CI")
    def test_authenticated_source_in_memory(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        self.assertFalse(os.path.lexists(root/town.MAP))
        old=(root/town.INDEX).read_bytes()
        files,proof=town.prepare(lambda path:town.cabo.read(root,path),"source",self.registry,self.catalog)
        self.assertEqual(set(files),{town.INDEX,town.MAP})
        self.assertEqual(proof,self.receipt["proof"])
        canyon,_=town.area.prepare(lambda path:town.cabo.read(root,path),"source",self.registry,self.catalog)
        base=town.cabo.loads(old)
        city=town.cabo.loads(files[town.INDEX])
        approach=town.cabo.loads(canyon[town.INDEX])
        composed=town.cabo.loads(town.cabo.serialize({**city,town.area.ID:approach[town.area.ID]}))
        self.assertEqual(len(composed),223)
        self.assertEqual({k:composed[k] for k in base},base)
        self.assertEqual((root/town.INDEX).read_bytes(),old)


if __name__=="__main__":
    unittest.main()
