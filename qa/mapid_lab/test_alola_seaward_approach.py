from copy import deepcopy
import unittest
from alola_seaward_approach import ownership, read, stage_in_memory


class SeawardApproachTests(unittest.TestCase):
    def setUp(self):
        self.doc=read("alola_seaward_approach_layout.json")
        self.palette=read("galar_mine01_source_roles.json")
        self.reg=read("extended_registry.json")
        self.candidates=read("alola_lab_candidate.json")

    def test_connected_dry_entrance_remains_uninstalled(self):
        ownership(self.reg,self.candidates)
        before=deepcopy(self.doc)
        preview=stage_in_memory(self.doc,self.palette)
        self.assertEqual(before,self.doc)
        self.assertEqual(preview["caps_sealed"],2)
        self.assertFalse(preview["integrated"])
        self.assertFalse(preview["native"])
        self.assertEqual(preview["maps_written"],0)
        self.assertEqual(preview["story_events"],0)

    def test_cutting_lower_shelf_is_detected(self):
        self.doc["rows"][22]="B"+"W"*32+"B"
        with self.assertRaisesRegex(ValueError,"cut off"):
            stage_in_memory(self.doc,self.palette)

    def test_breaking_any_boundary_is_rejected(self):
        self.doc["rows"][0]="B"*25+"."+"B"*8
        with self.assertRaisesRegex(ValueError,"boundary"):
            stage_in_memory(self.doc,self.palette)

    def test_changed_tile_roles_are_rejected(self):
        self.palette["roles"]["610"][0]=15
        with self.assertRaisesRegex(ValueError,"Mt. Moon"):
            stage_in_memory(self.doc,self.palette)

    def test_conflicting_reserved_id_is_rejected(self):
        self.reg["maps"]["alola:other:collision"]={"id":6037}
        with self.assertRaisesRegex(ValueError,"identity"):
            ownership(self.reg,self.candidates)

    def test_no_enabled_transfer(self):
        self.doc["caps"]["meadow"]["enabled"]=True
        with self.assertRaisesRegex(ValueError,"sealed"):
            stage_in_memory(self.doc,self.palette)


if __name__=="__main__":
    unittest.main()
