import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from alola_meadow_seaward_overlay import build_overlay, sealed_maps, verify_overlay
from alola_seaward_native_admission import admit, rebound
from server.ruby_marshal import loads


class NativeAdmission(unittest.TestCase):
    def test_rebinding_preserves_terrain_and_action_contract(self):
        a=sealed_maps()
        b=build_overlay(a)
        slots={6036:19,6037:26}
        x,y=rebound(a,slots),rebound(b,slots)
        self.assertEqual([loads(y[mid]).attrs["@tileset_id"] for mid in slots],[19,26])
        self.assertEqual(verify_overlay(x,y)["checked_actions"],2)
        self.assertEqual([loads(a[mid]).attrs["@tileset_id"] for mid in slots],[1,6])

    def test_subset_and_invalid_slots(self):
        a=sealed_maps()
        for bad in ({6036:2},{6036:2,6037:True},{6036:0,6037:6},{6036:1,6037:6,6038:6}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rebound(a,bad)

    def test_occupied_index_fails_before_palette_read(self):
        with TemporaryDirectory() as scratch, patch("alola_seaward_native_admission.safe_file") as read, patch(
            "alola_seaward_native_admission.loads",return_value={276:None,306:None,6038:None}
        ):
            with self.assertRaisesRegex(ValueError,"occupied"):
                admit(Path(scratch))
            self.assertEqual(read.call_count,1)

    def test_collision_file_is_case_insensitive(self):
        with TemporaryDirectory() as scratch, patch("alola_seaward_native_admission.safe_file") as read, patch(
            "alola_seaward_native_admission.loads",return_value={276:None,306:None}
        ):
            data=Path(scratch)/"Data"
            data.mkdir()
            f=data/"mAP06037.RXDATA"
            f.write_bytes(b"do not read or write")
            with self.assertRaisesRegex(ValueError,"already exists"):
                admit(Path(scratch))
            self.assertEqual(read.call_count,1)
            self.assertEqual(f.read_bytes(),b"do not read or write")


if __name__=="__main__":
    unittest.main()
