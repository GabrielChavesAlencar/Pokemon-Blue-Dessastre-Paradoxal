from copy import deepcopy
from hashlib import sha256
import json
import unittest

import galar_magnolia_house as m


def read(name):
    return json.loads((m.p.HERE/name).read_bytes())


class MagnoliaInterior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read("galar_magnolia_house_layout.json")
        cls.registry=read("extended_registry.json")
        cls.candidate=read("galar_lab_candidate.json")
        cls.source=read("galar_sonia_lab_source_roles.json")

    def flags(self,cells):
        used=set(cells)-{0}
        roles=self.source["roles"]
        self.assertTrue(used<=set(map(int,roles)))
        p=[0]*(max(used)+1)
        for t in used:
            p[t]=roles[str(t)][0]
        return p

    def mutate(self,x,y,s):
        doc=deepcopy(self.doc)
        row=doc["rows"][y]
        doc["rows"][y]=row[:x]+s+row[x+1:]
        return doc

    def test_exact_route2_and_home_reservations(self):
        m.validate_ids(self.registry,self.candidate)
        bad=deepcopy(self.registry)
        bad["maps"][m.KEY]["state"]="occupied"
        with self.assertRaisesRegex(ValueError,"future identity 7025"):
            m.validate_ids(bad,self.candidate)

    def test_pinned_roles_and_detached_marshal(self):
        cells,_,_=m.shape(self.doc)
        cells,dry,solid=m.passage(self.doc,self.flags(cells))
        self.assertEqual((len(dry),len(solid)),(299,133))
        raw=m.p.map_bytes(*m.SIZE,cells,3)
        data=m.p.loads(raw).attrs
        self.assertEqual(sha256(raw).hexdigest(),"c7ce3ebe42a23e0c1b5f89a09e38a5cc107ee836003871b83809976bba9b332b")
        self.assertEqual((data["@events"],data["@encounter_list"],data["@autoplay_bgm"]),({},[],False))

    def test_keep_the_only_door_sealed(self):
        with self.assertRaisesRegex(ValueError,"Rota 2 door unsealed"):
            m.shape(self.mutate(*m.SEALED["route_2_door"] ,"."))

    def test_dry_path_to_kitchen_with_all_scene_positions_occupied(self):
        _,dry,_=m.shape(self.doc)
        blocked={tuple(m.MARKS[f"table_{d}"]) for d in ("south","west","east")}
        start=tuple(m.MARKS["entrance"])
        kitchen=tuple(m.MARKS["kitchen_front"])
        self.assertIn(kitchen,m.p.reachable(start,dry-blocked))
        self.assertGreater(len(m.p.reachable(start,dry-blocked)),280)

    def test_no_location_actor_or_door_added_by_sheet(self):
        with self.assertRaisesRegex(ValueError,"unreviewed house"):
            m.shape(self.mutate(11,13,"X"))

    def test_keep_reviewed_table_and_kitchen_roles(self):
        for xy in (min(m.TABLE),min(m.CABINETS),min(m.CHAIRS)):
            with self.subTest(xy=xy),self.assertRaisesRegex(ValueError,"shared table"):
                m.shape(self.mutate(*xy,"."))

    def test_palette_passage_disagrees_on_blocking_table_base(self):
        cells,_,_=m.shape(self.doc)
        p=self.flags(cells)
        p[521]=0
        with self.assertRaisesRegex(ValueError,"source collision differs"):
            m.passage(self.doc,p)


if __name__=="__main__":
    unittest.main(verbosity=2)
