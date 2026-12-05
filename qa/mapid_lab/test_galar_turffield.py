from copy import deepcopy
from hashlib import sha256
import unittest

from galar_turffield import (
    BASE_BLOCKED, RESERVED, SEALED, WALL, geometry, read, serialize, validate_ids, verify_palette,
)


class Turffield(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read("galar_turffield_layout.json")
        cls.reg=read("extended_registry.json")
        cls.plan=read("galar_lab_candidate.json")
        cls.proof=read("galar_turffield_source_roles.json")

    def palette(self,cells):
        used=set(cells)-{0}
        a,b,c=([0]*(max(used)+1) for _ in range(3))
        for t in used:
            a[t],b[t],c[t]=self.proof["roles"][str(t)]
        return a,b,c

    def put(self,doc,x,y,glyph):
        row=doc["rows"][y]
        doc["rows"][y]=row[:x]+glyph+row[x+1:]

    def test_existing_ids_are_unchanged_and_exterior_owns_7003(self):
        validate_ids(self.reg,self.plan)
        for mid,*_ in RESERVED:
            bad=deepcopy(self.reg)
            bad["maps"]["duplicate"]={"owner":"other","id":mid,"state":"reserved"}
            with self.subTest(mid=mid),self.assertRaisesRegex(ValueError,"ambiguous Galar exterior"):
                validate_ids(bad,self.plan)

    def test_exact_roles_paths_and_canonical_map_bytes(self):
        cells,by=geometry(self.doc)
        self.assertEqual(verify_palette(cells,by,*self.palette(cells)),(1991,(49,28,10,42)))
        self.assertEqual((len(by["Q"]),len(by["R"]),len(by["X"])),(24,117,15))
        self.assertFalse(BASE_BLOCKED & {0,390})
        self.assertEqual(sha256(serialize(cells,1)).hexdigest(),self.proof["receipt"]["map_sha256"])
        self.assertEqual(self.proof["receipt"]["map_sha256"],
                         "7976c21222b86e7aae98f6daf57f03cc8fbb56c18ee50501a001b8efb81bd048")

    def test_keep_two_real_routes_and_both_facade_doors_closed(self):
        for name,(x,y) in SEALED.items():
            bad=deepcopy(self.doc)
            self.put(bad,x,y,"P")
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"both route caps"):
                geometry(bad)

    def test_no_new_ford_or_second_bridge(self):
        bad=deepcopy(self.doc)
        self.put(bad,50,8,"P")
        with self.assertRaisesRegex(ValueError,"one dry bridge"):
            geometry(bad)

    def test_ornamental_terrace_cannot_leak(self):
        bad=deepcopy(self.doc)
        self.put(bad,10,30,".")
        with self.assertRaisesRegex(ValueError,"terrace"):
            geometry(bad)

    def test_geo_marker_cannot_drift_into_town(self):
        bad=deepcopy(self.doc)
        self.put(bad,12,5,".")
        self.put(bad,29,18,"Q")
        with self.assertRaisesRegex(ValueError,"geoglyph marker"):
            geometry(bad)

    def test_partially_walkable_base_wall_or_new_priority_are_invalid(self):
        cells,by=geometry(self.doc)
        for index,tile,value in ((0,WALL,8),(1,1960,2),(2,1990,2)):
            args=self.palette(cells)
            args[index][tile]=value
            with self.subTest(tile=tile),self.assertRaisesRegex(ValueError,"Kanto roles"):
                verify_palette(cells,by,*args)


if __name__=="__main__":
    unittest.main(verbosity=2)
