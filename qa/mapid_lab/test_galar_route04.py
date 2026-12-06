from copy import deepcopy
from hashlib import sha256
import unittest

from galar_route04 import (
    DEEP_WATER, MID, RESERVATIONS, SEALED, WALL, geometry, passage, read, serialize, validate_ids,
)


class Route4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read("galar_route04_layout.json")
        cls.reg=read("extended_registry.json")
        cls.plan=read("galar_lab_candidate.json")
        cls.roles=read("galar_route02_source_roles.json")["roles"]

    def palette(self,cells):
        used=set(cells)-{0}
        p,pri,tags=([0]*(max(used)+1) for _ in range(3))
        for tile in used:
            p[tile],pri[tile],tags[tile]=self.roles[str(tile)]
        return p,pri,tags

    def set_tile(self,doc,x,y,c):
        row=doc["rows"][y]
        doc["rows"][y]=row[:x]+c+row[x+1:]

    def test_reserved_identity_and_both_genuine_neighbors(self):
        validate_ids(self.reg,self.plan)
        for mid,*_ in RESERVATIONS:
            bad=deepcopy(self.reg)
            bad["maps"]["duplicate"]={"id":mid,"owner":"galar","state":"reserved"}
            with self.subTest(mid=mid),self.assertRaisesRegex(ValueError,"ambiguous reserved"):
                validate_ids(bad,self.plan)

    def test_authentic_kanto_roles_and_no_encounters(self):
        cells,by=geometry(self.doc)
        dry,steps=passage(cells,by,*self.palette(cells))
        self.assertEqual((len(dry),steps,len(by["P"]),len(by["G"]),len(by["R"])),(1357,43,156,449,145))
        self.assertNotIn(390,cells)
        self.assertEqual(sha256(serialize(cells,1)).hexdigest(),
                         "811be58d9ca19620260fc21be7f13d2968a368f77fe754f87db4c0b63cf094c1")

    def test_north_and_south_caps_remain_unopened(self):
        for name,(x,y) in SEALED.items():
            bad=deepcopy(self.doc)
            self.set_tile(bad,x,y,"P")
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"both genuine mouths"):
                geometry(bad)

    def test_direct_path_may_not_force_a_field_detour(self):
        bad=deepcopy(self.doc)
        for x in (26,27,28):
            self.set_tile(bad,x,19,".")
        with self.assertRaisesRegex(ValueError,"main dry road"):
            geometry(bad)

    def test_paddocks_have_no_unreviewed_exit(self):
        bad=deepcopy(self.doc)
        self.set_tile(bad,19,7,".")
        with self.assertRaisesRegex(ValueError,"paddock has an unsolicited"):
            geometry(bad)

    def test_no_water_approach(self):
        bad=deepcopy(self.doc)
        self.set_tile(bad,45,17,".")
        with self.assertRaisesRegex(ValueError,"isolated river"):
            geometry(bad)

    def test_reject_wrong_wall_shallow_water_and_an_encounter_tag(self):
        cells,by=geometry(self.doc)
        for n,tile,value in ((0,WALL,0),(0,DEEP_WATER,0),(2,485,2)):
            args=self.palette(cells)
            args[n][tile]=value
            with self.subTest(tile=tile),self.assertRaisesRegex(ValueError,"wrong Kanto role"):
                passage(cells,by,*args)


if __name__=="__main__":
    unittest.main(verbosity=2)
