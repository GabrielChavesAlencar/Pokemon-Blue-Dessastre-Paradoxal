"""Check the Academy route witness without creating a map or opening the hall."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_a04aa_academy_approach as aa


class AcademyClosedWalk(unittest.TestCase):
    def setUp(self):
        get=lambda p:aa.cabo.json_read(aa.cabo.HERE/p)
        self.layout=get(aa.city.LAYOUT)
        self.receipt=get("paldea_a04aa_academy_approach_receipt.json")
        self.reg=get("extended_registry.json")
        self.catalog=get("paldea_lab_candidate.json")
        hall=get("paldea_academy_foyer_palette_receipt.json")
        self.ct=aa.city.terrain(self.layout)
        self.ft=aa.foyer.geometry()
        self.cp=[15]*4400
        self.fp=[15]*568
        self.priority=[0]*568
        for tbl,g in ((self.cp,self.receipt["city_passage"]),
                      (self.fp,hall["passage"]),(self.priority,hall["priority"])):
            for i,v in g.items():
                tbl[int(i)]=v

    def inspect(self):
        return aa.audit(self.layout,self.ct,self.cp,self.ft,self.fp,self.priority)

    def test_ninety_two_static_steps_and_no_new_traversal(self):
        aa.city.own_slot(self.reg,self.catalog)
        aa.foyer.ownership(self.reg,self.catalog)
        p=self.inspect()
        self.assertEqual(p,self.receipt["proof"])
        self.assertEqual(p["steps_static"],92)
        self.assertEqual(p["city"]["ascent"],[8]*33)
        self.assertEqual(p["foyer"]["inward"],[8]*13)
        self.assertEqual(p["city"]["descent"],[2]*33)
        self.assertEqual(p["foyer"]["return"],[2]*13)
        self.assertEqual(p["active_transfers"],0)
        self.assertFalse(p["native_academy_traversal"])
        print(aa.MARKER,"92 static steps in two separate maps; exits remain sealed")

    def test_broken_center_stair_blocks_exact_walk(self):
        self.ct[1][26+15*self.layout["width"]]=aa.city.STONE
        with self.assertRaises(ValueError):
            self.inspect()

    def test_reject_unsealed_academy_facade_and_foyer(self):
        for city in (False,True):
            with self.subTest(city=city):
                if city:
                    terrain=deepcopy(self.ct)
                    terrain[1][26+8*self.layout["width"]]=0
                    args=(terrain,self.cp,self.ft,self.fp,self.priority)
                else:
                    terrain=deepcopy(self.ft)
                    terrain[1][15+23*aa.foyer.W]=0
                    args=(self.ct,self.cp,terrain,self.fp,self.priority)
                with self.assertRaises(ValueError):
                    aa.audit(self.layout,*args)

    def test_no_teleport_or_one_way_step(self):
        through=lambda points,p:aa.leg(self.ft,aa.foyer.W,aa.foyer.H,p,points)
        with self.assertRaisesRegex(ValueError, "not one physical step"):
            through([(15,22),(15,9)],self.fp)
        tile=self.ft[0][15+21*aa.foyer.W]
        self.fp[tile]|=1
        with self.assertRaisesRegex(ValueError,"step blocked"):
            through([(15,22),(15,21)],self.fp)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"source archive not transferred to lightweight Actions")
    def test_actual_two_palette_anchors(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        self.assertFalse(os.path.lexists(root/aa.CITY_MAP))
        self.assertFalse(os.path.lexists(root/aa.foyer.MAP))
        old=aa.cabo.read(root,aa.INDEX)
        self.assertEqual(aa.verify_source(lambda p:aa.cabo.read(root,p),self.layout,self.reg,self.catalog),
                         self.receipt["proof"])
        self.assertEqual(aa.cabo.read(root,aa.INDEX),old)


if __name__=="__main__":
    unittest.main()
