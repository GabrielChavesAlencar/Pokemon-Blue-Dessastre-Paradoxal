from copy import deepcopy
from hashlib import sha256
import unittest

from galar_mine01 import (
    RESERVED, SEALED, geometry, read, routes, serialize, validate_ids, verify_roles,
)


class GalarMine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read("galar_mine01_layout.json")
        cls.reg=read("extended_registry.json")
        cls.plan=read("galar_lab_candidate.json")
        cls.proof=read("galar_mine01_source_roles.json")

    def palette(self):
        roles=self.proof["roles"]
        p,pri,tags=([0]*1976 for _ in range(3))
        for tile,role in roles.items():
            p[int(tile)],pri[int(tile)],tags[int(tile)]=role
        return p,pri,tags

    def draw(self,doc,x,y,value):
        row=doc["rows"][y]
        doc["rows"][y]=row[:x]+value+row[x+1:]

    def test_exact_reserved_ids_and_mine_2_remains_distinct(self):
        validate_ids(self.reg,self.plan)
        for mid,*_ in RESERVED:
            bad=deepcopy(self.reg)
            bad["maps"]["duplicate"]={"id":mid,"owner":"galar","state":"reserved"}
            with self.subTest(mid=mid),self.assertRaisesRegex(ValueError,"conflicting reserved"):
                validate_ids(bad,self.plan)

    def test_cave_atlas_roles_and_real_serialization(self):
        cells,by=geometry(self.doc)
        dry,paths=verify_roles(cells,by,*self.palette())
        self.assertEqual((len(dry),paths,len(by["T"]),len(by["X"])),(781,(47,41),44,21))
        self.assertEqual(self.proof["receipt"]["map_sha256"],
                         "928e2108a2c315d27126041067ea5e8a7e2691bcaac89a5d9eaa75b4d035bfb5")
        self.assertEqual(sha256(serialize(cells,6)).hexdigest(),self.proof["receipt"]["map_sha256"])

    def test_all_three_distinct_mouths_sealed(self):
        for name,(x,y) in SEALED.items():
            bad=deepcopy(self.doc)
            self.draw(bad,x,y,"P")
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"three mouths"):
                geometry(bad)

    def test_bridge_is_only_route_to_north(self):
        bad=deepcopy(self.doc)
        for y in range(15,22):
            self.draw(bad,30,y,".")
        with self.assertRaisesRegex(ValueError,"only dry crossing"):
            geometry(bad)

    def test_wrong_cave_floor_or_wall_collision_fails_closed(self):
        cells,by=geometry(self.doc)
        for i,tile,value in ((0,539,15),(0,494,0),(2,521,0)):
            args=self.palette()
            args[i][tile]=value
            with self.subTest(i=i,tile=tile),self.assertRaisesRegex(ValueError,"tile roles"):
                verify_roles(cells,by,*args)

    def test_track_impressions_are_not_merged(self):
        bad=deepcopy(self.doc)
        for y in range(15,22):
            self.draw(bad,33,y,"T")
        with self.assertRaisesRegex(ValueError,"missing plank bridge"):
            geometry(bad)

    def test_mine_cannot_steal_second_mine_identity(self):
        bad=deepcopy(self.doc)
        bad["id"]=7027
        with self.assertRaisesRegex(ValueError,"first mine identity"):
            geometry(bad)


if __name__=="__main__":
    unittest.main(verbosity=2)
