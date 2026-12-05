"""A04x foyer tests from the authenticated indoor palette summary."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_academy_foyer as foyer


class AcademyFoyer(unittest.TestCase):
    def setUp(self):
        self.registry=foyer.cabo.json_read(foyer.cabo.HERE/"extended_registry.json")
        self.catalog=foyer.cabo.json_read(foyer.cabo.HERE/"paldea_lab_candidate.json")
        self.raw=foyer.cabo.json_read(foyer.cabo.HERE/"paldea_academy_foyer_palette_receipt.json")
        self.planes=foyer.geometry()
        self.passage=[15]*568
        self.priority=[0]*568
        for key,value in self.raw["passage"].items():
            self.passage[int(key)]=value
        for key,value in self.raw["priority"].items():
            self.priority[int(key)]=value

    def test_pinned_museum_tiles_and_original_empty_foyer(self):
        foyer.ownership(self.registry,self.catalog)
        self.assertEqual(foyer.TABLES,self.raw["table_sha256"])
        self.assertEqual(foyer.ART_SHA,self.raw["proof"]["palette_art_sha256"])
        self.assertEqual({n for p in self.planes for n in p if n},{int(k) for k in self.raw["passage"]})
        self.assertEqual(foyer.verify(self.planes,self.passage,self.priority),572)
        raw=foyer.cabo.pack({"width":foyer.W,"height":foyer.H},foyer.SLOT,self.planes)
        self.assertEqual(foyer.cabo.sha(raw),self.raw["proof"]["map_sha256"])
        m=foyer.cabo.loads(raw).attrs
        self.assertEqual((m["@events"],m["@encounter_list"],m["@autoplay_bgm"],m["@autoplay_bgs"]),
                         ({},[],False,False))
        print(foyer.MARKER,"map=8031 static_cells=572 landmarks=7 active_transfers=0")

    def test_closed_stairs_require_real_high_priority_tile(self):
        p=self.priority[:]
        p[391]=0
        with self.assertRaisesRegex(ValueError,"staircase may not"):
            foyer.verify(self.planes,self.passage,p)

    def test_no_unreviewed_open_door(self):
        wrong=deepcopy(self.planes)
        x,y=foyer.DOOR
        wrong[1][x+y*foyer.W]=0
        with self.assertRaisesRegex(ValueError,"entrance must stay sealed"):
            foyer.verify(wrong,self.passage,self.priority)

    def test_no_unwalkable_reception_pose_or_enterable_counter(self):
        wrong=deepcopy(self.planes)
        x,y=foyer.LANDMARKS["reception_front"]
        wrong[1][x+y*foyer.W]=foyer.WALL
        with self.assertRaisesRegex(ValueError,"reception_front"):
            foyer.verify(wrong,self.passage,self.priority)
        fake=self.passage[:]
        fake[459]=0
        with self.assertRaisesRegex(ValueError,"furniture could"):
            foyer.verify(self.planes,fake,self.priority)

    def test_no_change_of_slot_ownership(self):
        wrong=deepcopy(self.catalog)
        next(row for row in wrong["maps"] if row["id"]==foyer.ID)["state"]="occupied"
        with self.assertRaisesRegex(ValueError,"unreviewed Academy reservation"):
            foyer.ownership(self.registry,wrong)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"actual indoor palette not made available in light CI")
    def test_real_pinned_source(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        self.assertFalse(os.path.lexists(root/foyer.MAP))
        original=(root/foyer.INDEX).read_bytes()
        files,proof=foyer.prepare(lambda path:foyer.cabo.read(root,path),self.registry,self.catalog)
        self.assertEqual(proof,self.raw["proof"])
        self.assertEqual(set(files),{foyer.MAP,foyer.INDEX})
        self.assertEqual((root/foyer.INDEX).read_bytes(),original)


if __name__=="__main__":
    unittest.main()
