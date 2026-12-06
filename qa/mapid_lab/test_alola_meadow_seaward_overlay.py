from copy import deepcopy
import unittest

from alola_meadow_seaward_overlay import CAVE, MEADOW, EVENT_CLASSES, build_overlay, loads, sealed_maps, serialize, verify_overlay


class TransferContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=sealed_maps()
        cls.overlay=build_overlay(cls.original)

    def test_original_maps_untouched_and_return_points_exact(self):
        sealed=deepcopy(self.original)
        self.assertEqual(self.overlay,build_overlay(self.original))
        self.assertEqual(sealed,self.original)
        result=verify_overlay(self.original,self.overlay)
        self.assertEqual(result["checked_actions"],2)
        self.assertFalse(result["native"])
        self.assertFalse(result["lower_cave_open"])

    def test_without_action_no_crossing(self):
        changed=dict(self.overlay)
        m=loads(changed[MEADOW])
        m.attrs["@events"][901].attrs["@pages"][0].attrs["@trigger"]=1
        changed[MEADOW]=serialize(m,EVENT_CLASSES)
        with self.assertRaisesRegex(ValueError,"require Action"):
            verify_overlay(self.original,changed)

    def test_wrong_return_coordinate_fails(self):
        changed=dict(self.overlay)
        m=loads(changed[CAVE])
        m.attrs["@events"][901].attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][3]=17
        changed[CAVE]=serialize(m,EVENT_CLASSES)
        with self.assertRaisesRegex(ValueError,"non-reciprocal"):
            verify_overlay(self.original,changed)

    def test_new_event_in_lower_cave_is_refused(self):
        changed=dict(self.overlay)
        m=loads(changed[CAVE])
        m.attrs["@events"][902]=deepcopy(m.attrs["@events"][901])
        changed[CAVE]=serialize(m,EVENT_CLASSES)
        with self.assertRaisesRegex(ValueError,"unexpected action"):
            verify_overlay(self.original,changed)

    def test_reapplication_or_unrelated_map_is_refused(self):
        for data in (self.overlay, {**self.original,6038:self.original[CAVE]}):
            with self.assertRaisesRegex(ValueError,"exact two sealed QA records"):
                build_overlay(data)


if __name__=="__main__":
    unittest.main()
