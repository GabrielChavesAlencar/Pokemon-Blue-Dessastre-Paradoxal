"""Structural Wedgehurst tests; synthetic flags, no Windows or gameplay assertion."""
from copy import deepcopy
import json
import unittest
import galar_wedgehurst as w


class Wedgehurst(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((w.HERE/"galar_wedgehurst_layout.json").read_bytes())
        cls.reg = json.loads((w.HERE/"extended_registry.json").read_bytes())
        cls.candidates = json.loads((w.HERE/"galar_lab_candidate.json").read_bytes())

    def test_sealed_facades_walk_bridge_and_ends(self):
        width,height,tiles,path,bridge,water,barriers = w.geometry(self.doc)
        self.assertEqual((width,height,len(path),len(bridge),len(water)),(38,30,143,6,83))
        self.assertFalse(path & (water | barriers))
        start,end = (tuple(w.MARKS[k]) for k in ("south_route01","north_route02"))
        self.assertIn(end,w.reachable(start,path))
        self.assertNotIn(end,w.reachable(start,path-bridge))
        self.assertTrue({tuple(p) for p in w.CAPS.values()} <= barriers)

    def test_boundary_mutations_and_registry_collisions_fail(self):
        w.validate_ids(self.reg,self.candidates)
        reg = deepcopy(self.reg)
        reg["maps"]["galar:duplicate_lab"] = {"id":7024}
        with self.assertRaisesRegex(ValueError,"collision for 7024"):
            w.validate_ids(reg,self.candidates)
        edited = deepcopy(self.doc)
        row = edited["rows"][0]
        edited["rows"][0] = row[:19]+"P"+row[20:]
        with self.assertRaisesRegex(ValueError,"border is not sealed"):
            w.geometry(edited)
        edited = deepcopy(self.doc)
        row = edited["rows"][19]
        edited["rows"][19] = row[:15]+"RRR"+row[18:]
        with self.assertRaisesRegex(ValueError,"bridge crossing is missing"):
            w.geometry(edited)

    def test_native_container_has_no_story_travel_or_encounter_objects(self):
        width,height,tiles,path,bridge,water,barriers = w.geometry(self.doc)
        raw = w.map_bytes(width,height,tiles,1)
        native = w.loads(raw)
        self.assertEqual(native.name,"RPG::Map")
        self.assertEqual(w.table_values(native.attrs["@data"]),
                         ((3,width,height,3),tuple(tiles)))
        self.assertEqual(native.attrs["@events"],{})
        self.assertEqual(native.attrs["@encounter_list"],[])
        self.assertFalse(native.attrs["@autoplay_bgm"] or native.attrs["@autoplay_bgs"])
        for x,y in water:
            self.assertEqual(tiles[y*width+x],w.WATER)


if __name__ == "__main__":
    unittest.main()
