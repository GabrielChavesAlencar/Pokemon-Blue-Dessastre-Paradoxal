"""Check the sealed station layout without running the engine or railway scripts."""
from copy import deepcopy
import json
import unittest
import galar_wedgehurst_station as s


class Station(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((s.HERE/"galar_wedgehurst_station_layout.json").read_bytes())
        cls.reg = json.loads((s.HERE/"extended_registry.json").read_bytes())
        cls.cand = json.loads((s.HERE/"galar_lab_candidate.json").read_bytes())

    def test_authentication_digest_is_full_sha256(self):
        self.assertRegex(s.PNG_SHA, r"^[0-9a-f]{64}$")

    def test_station_id_collision_fails_before_staging(self):
        s.validate_ids(self.reg,self.cand)
        reg = deepcopy(self.reg)
        reg["maps"]["galar:duplicate_station"] = {"id":7023}
        with self.assertRaisesRegex(ValueError,"collision for 7023"):
            s.validate_ids(reg,self.cand)

    def test_public_services_and_closed_train(self):
        w,h,cells,public,blocked = s.geometry(self.doc)
        self.assertEqual((w,h,len(public),len(blocked)),(27,18,295,191))
        self.assertEqual(public,s.reachable(tuple(s.MARKS["vestibule"]),public))
        self.assertTrue({tuple(x) for x in s.MARKS.values()} <= public)
        self.assertTrue({tuple(x) for x in s.CAPS.values()} <= blocked)
        roof = deepcopy(self.doc)
        roof["rows"][3] = roof["rows"][3].replace("X",".",1)
        with self.assertRaisesRegex(ValueError,"boundary no longer sealed"):
            s.geometry(roof)

    def test_station_marshals_with_no_door_rail_or_commerce_events(self):
        w,h,cells,public,blocked = s.geometry(self.doc)
        raw = s.map_bytes(w,h,cells,2)
        native = s.loads(raw)
        self.assertEqual(native.name,"RPG::Map")
        self.assertEqual(s.table_values(native.attrs["@data"]),
                         ((3,w,h,3),tuple(cells)))
        self.assertEqual(native.attrs["@events"],{})
        self.assertEqual(native.attrs["@encounter_list"],[])
        self.assertFalse(native.attrs["@autoplay_bgm"] or native.attrs["@autoplay_bgs"])
        flags = [0] * 2000
        for t in (416,542,1538,1539,1569,1570):
            flags[t] = 15
        self.assertEqual(s.dry_cells(w,h,cells,flags),public)


if __name__ == "__main__":
    unittest.main()
