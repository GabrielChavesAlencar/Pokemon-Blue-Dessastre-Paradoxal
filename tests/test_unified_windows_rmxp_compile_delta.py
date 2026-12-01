import unittest
from unittest.mock import patch
from qa.unified_campaign import windows_rmxp_compile_delta as delta

A, B, C, D = (c*64 for c in "abcd")

class DifferentialTest(unittest.TestCase):
    def test_accept_expected_baseline_rewrite_and_show_inserted_changes_without_promoting(self):
        with (patch.object(delta,"snapshot",side_effect=[{27:B},{27:B,622:D}]),
              patch.object(delta,"_read",return_value=b"same"),
              patch.object(delta,"loads",side_effect=[{27:"same"},{27:"same",622:"new"},
                                                      [None,"tile"],[None,"tile","new"]])):
            result=delta.compare("baseline","mixed",{27:A},{622:C})
        self.assertTrue(result["no_extra_native_migration_impact"])
        self.assertEqual(result["baseline_native_rewrites"],1)
        self.assertEqual(result["mixed_johto_rewritten"],[622])
        self.assertFalse(result["can_install"])

    def test_new_native_change_blocks_even_if_both_versions_rewrote_the_map(self):
        with (patch.object(delta,"snapshot",side_effect=[{27:B},{27:D,622:C}]),
              patch.object(delta,"_read",return_value=b"same"),
              patch.object(delta,"loads",side_effect=[{27:"same"},{27:"same",622:"new"},
                                                      [None,"tile"],[None,"tile2","new"]])):
            result=delta.compare("baseline","mixed",{27:A},{622:C})
        self.assertFalse(result["no_extra_native_migration_impact"])
        self.assertEqual(result["mixed_extra_native_differences"],[27])
        self.assertFalse(result["native_tileset_prefix_equal"])

    def test_reject_unplanned_map_and_id_collision(self):
        with (patch.object(delta,"snapshot",side_effect=[{27:B},{27:B,621:B,622:D}]),
              patch.object(delta,"_read",return_value=b"unused")):
            with self.assertRaisesRegex(ValueError,"fora do plano"):
                delta.compare("baseline","mixed",{27:A},{622:C})
        with self.assertRaisesRegex(ValueError,"distintos"):
            delta.compare_snapshots(None,None,{27:A},{27:C})

if __name__=="__main__": unittest.main()
