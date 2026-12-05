from copy import deepcopy
from hashlib import sha256
import unittest

from galar_route03 import (
    GRASS, MID, RESERVED, SEALED, SOLID, actual_passage, geometry, read, validate_ids, wrap_map,
)


class Route3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read("galar_route03_layout.json")
        cls.registry=read("extended_registry.json")
        cls.candidate=read("galar_lab_candidate.json")
        cls.roles=read("galar_route02_source_roles.json")["roles"]

    def palette(self,cells):
        used=(set(cells)-{0})|SOLID
        p,pri,tags=([0]*(max(used)+1) for _ in range(3))
        for tile in used:
            p[tile],pri[tile],tags[tile]=self.roles[str(tile)]
        return p,pri,tags

    def edit(self,doc,x,y,tile):
        row=doc["rows"][y]
        doc["rows"][y]=row[:x]+tile+row[x+1:]

    def test_ownership_is_unique_for_the_route_and_both_real_neighbors(self):
        validate_ids(self.registry,self.candidate)
        for mid,*_ in RESERVED:
            bad=deepcopy(self.registry)
            bad["maps"]["duplicate"]={"id":mid,"owner":"other","state":"reserved"}
            with self.subTest(mid=mid),self.assertRaisesRegex(ValueError,"reserved Galar ID"):
                validate_ids(bad,self.candidate)

    def test_reviewed_palette_serializes_7013_only(self):
        cells,by=geometry(self.doc)
        self.assertEqual(actual_passage(cells,by,*self.palette(cells)),(516,64))
        self.assertEqual((len(by["I"]),len(by["G"]),len(by["F"])),(43,60,25))
        self.assertEqual(sha256(wrap_map(cells,1)).hexdigest(),
                         "e68b36d9451a30fffe6211906054e76cc9135891c50adc0ddd17188e40b82977")

    def test_four_thresholds_are_inert(self):
        for name,(x,y) in SEALED.items():
            bad=deepcopy(self.doc)
            self.edit(bad,x,y,"P")
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"physical route limit"):
                geometry(bad)

    def test_no_cliff_bypass_from_motostoke(self):
        bad=deepcopy(self.doc)
        for x in range(12,16):
            self.edit(bad,x,13,".")
        with self.assertRaisesRegex(ValueError,"cliff has an unsolicited dry connection"):
            geometry(bad)

    def test_no_indiscriminate_passability(self):
        cells,by=geometry(self.doc)
        for index,tile,value in ((0,1665,0),(1,390,1),(2,GRASS,0)):
            args=self.palette(cells)
            args[index][tile]=value
            with self.subTest(index=index,tile=tile),self.assertRaisesRegex(ValueError,"wrong exact Kanto"):
                actual_passage(cells,by,*args)

    def test_the_upper_or_lower_fork_cannot_be_replaced_by_grass(self):
        for rows in (range(15,18),range(28,31)):
            bad=deepcopy(self.doc)
            for y in rows:
                self.edit(bad,36,y,"G")
            with self.assertRaisesRegex(ValueError,"branches|dry network"):
                geometry(bad)

    def test_reject_an_extra_map_identity(self):
        bad=deepcopy(self.doc)
        bad["id"]=MID+1
        with self.assertRaisesRegex(ValueError,"wrong Route 3 layout"):
            geometry(bad)


if __name__=="__main__":
    unittest.main(verbosity=2)
