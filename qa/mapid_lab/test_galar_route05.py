from copy import deepcopy
from hashlib import sha256
import unittest

from galar_route05 import (
    RESERVED, SEALED, WATER, geometry, read, serialize, validate_ids, verify_palette,
)


class Route5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout=read("galar_route05_layout.json")
        cls.registry=read("extended_registry.json")
        cls.candidate=read("galar_lab_candidate.json")
        cls.receipt=read("galar_route05_source_roles.json")

    def paint(self,d,x,y,c):
        row=d["rows"][y]
        d["rows"][y]=row[:x]+c+row[x+1:]

    def palette(self,cells):
        used=set(cells)-{0}
        p,pri,tags=([0]*(max(used)+1) for _ in range(3))
        for i in used:
            p[i],pri[i],tags[i]=self.receipt["roles"][str(i)]
        return p,pri,tags

    def test_known_reservations_nursery_not_assigned_bridge_field_is_distinct(self):
        validate_ids(self.registry,self.candidate)
        for mid,*_ in RESERVED:
            r=deepcopy(self.registry)
            r["maps"]["duplicate"]={"owner":"other","id":mid,"state":"reserved"}
            with self.subTest(mid=mid),self.assertRaisesRegex(ValueError,"ambiguous reserved"):
                validate_ids(r,self.candidate)

    def test_kanto_role_tables_geometry_counts_and_deterministic_map(self):
        cells,by=geometry(self.layout)
        self.assertEqual(verify_palette(cells,by,*self.palette(cells)),(1499,79,217))
        self.assertEqual((len(by["X"]),len(by["Q"]),len(by["G"])),(78,35,255))
        self.assertNotIn(390,cells)
        self.assertEqual(sha256(serialize(cells,1)).hexdigest(),self.receipt["receipt"]["map_sha256"])
        self.assertEqual(self.receipt["receipt"]["map_sha256"],
                         "da89f9642a259def2dc568f2c39f78fe97e51a26371fcafc26c3070bafac6fff")

    def test_two_borders_and_creche_door_are_sealed(self):
        for n,(x,y) in SEALED.items():
            bad=deepcopy(self.layout)
            self.paint(bad,x,y,"P")
            with self.subTest(name=n),self.assertRaisesRegex(ValueError,"must stay sealed"):
                geometry(bad)

    def test_cannot_add_a_dry_ford_to_hulbury(self):
        bad=deepcopy(self.layout)
        for x in range(1,77):
            self.paint(bad,x,2,"P")
        for y in range(3,7):
            self.paint(bad,64,y,"P")
        with self.assertRaisesRegex(ValueError,"only east-west crossing"):
            geometry(bad)

    def test_bridge_rail_prevents_leak_into_wild_area(self):
        bad=deepcopy(self.layout)
        self.paint(bad,48,17,"P")
        with self.assertRaisesRegex(ValueError,"single bridge, parapets"):
            geometry(bad)

    def test_optional_low_loop_is_not_a_ford_and_pond_stays_isolated(self):
        bad=deepcopy(self.layout)
        self.paint(bad,25,33,".")
        with self.assertRaisesRegex(ValueError,"water edge"):
            geometry(bad)
        bad=deepcopy(self.layout)
        self.paint(bad,8,27,"F")
        with self.assertRaisesRegex(ValueError,"lower detour"):
            geometry(bad)

    def test_passability_rejects_a_blocked_deck_or_walkable_water(self):
        cells,by=geometry(self.layout)
        for idx,tile,v in ((0,688,15),(0,WATER,0),(2,485,2)):
            args=self.palette(cells)
            args[idx][tile]=v
            with self.subTest(tile=tile),self.assertRaisesRegex(ValueError,"exact deck"):
                verify_palette(cells,by,*args)


if __name__=="__main__":
    unittest.main(verbosity=2)
