"""Validate B01d shapes without mounting, scripting, or playing a game."""
from copy import deepcopy
import unittest
import galar_b01d_terrain as d


class B01d(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = d.read_doc("galar_b01d_terrain_layouts.json")

    def test_both_ids_are_exclusive_and_duplicate_rejected(self):
        reg,proposed = (d.read_doc(name) for name in ("extended_registry.json","galar_lab_candidate.json"))
        d.validate_ids(reg,proposed)
        reg["maps"]["foreign:house"] = {"id":7021}
        with self.assertRaisesRegex(ValueError,"map ID 7021"):
            d.validate_ids(reg,proposed)

    def test_house_remains_single_floor_and_sealed(self):
        w,h,tiles,land,walls = d.home(self.spec["maps"]["home"])
        self.assertEqual((w,h,len(land)),(34,13,292))
        self.assertTrue(all(tuple(v) in land for v in d.MARKS_HOME.values()))
        self.assertTrue(all(tuple(v) in walls for v in d.CAPS_HOME.values()))
        edited = deepcopy(self.spec["maps"]["home"])
        r = edited["rows"][4]
        edited["rows"][4] = r[:8]+"."+r[9:]
        with self.assertRaisesRegex(ValueError,"four-room layout"):
            d.home(edited)

    def test_weald_bridge_and_deep_branch_fail_closed(self):
        w,h,tiles,trail,bridge,solid = d.weald(self.spec["maps"]["weald"])
        self.assertEqual((w,h,len(trail),len(bridge)),(35,26,110,6))
        self.assertTrue(tuple(d.MARKS_WEALD["fog_boundary"]) not in
                        d.reachable(tuple(d.MARKS_WEALD["postwick"]),trail-bridge))
        edit = deepcopy(self.spec["maps"]["weald"])
        row = edit["rows"][0]
        edit["rows"][0] = row[:7]+"P"+row[8:]
        with self.assertRaisesRegex(ValueError,"fog boundary"):
            d.weald(edit)
        edit = deepcopy(self.spec["maps"]["weald"])
        row = edit["rows"][18]
        edit["rows"][18] = row[:18]+"PPP"+row[21:]
        with self.assertRaisesRegex(ValueError,"forest bridge"):
            d.weald(edit)

    def test_rm_xp_containers_have_no_events_encounters_or_story_records(self):
        shapes = d.geometry(self.spec)
        hashes = []
        for k,shape in shapes.items():
            w,h,tiles,*_ = shape
            raw = d.map_bytes(w,h,tiles,1 if k=="weald" else 2)
            native = d.loads(raw)
            self.assertEqual(native.name,"RPG::Map")
            self.assertEqual(d.table_values(native.attrs["@data"]),((3,w,h,3),tuple(tiles)))
            self.assertEqual(native.attrs["@events"],{})
            self.assertEqual(native.attrs["@encounter_list"],[])
            self.assertFalse(native.attrs["@autoplay_bgm"] or native.attrs["@autoplay_bgs"])
            hashes.append(raw)
        self.assertNotEqual(*hashes)


if __name__ == "__main__":
    unittest.main()
