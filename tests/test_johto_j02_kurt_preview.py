"""J02 focused source/scaffold tests for Kurt, no gameplay."""
import unittest

from check_johto_j02_kurt_preview_receipt import exercise_preview, source_contract


class JohtoKurtPreviewTests(unittest.TestCase):
    def test_pinned_owner_and_actual_direct_legacy_warps(self):
        row = source_contract()
        self.assertEqual(row["legacy_map_id"], 696)
        self.assertEqual(row["candidate_status"], "mission_and_item_candidate")
        self.assertFalse(row["approved_to_allocate_or_mount"])
        proof = exercise_preview(azalea_story=True)
        self.assertEqual(proof["owner"], "JOHTO/AZALEA_KURT")
        self.assertEqual(proof["legacy_callback"], "BlueJohtoAzalea.kurt")
        self.assertEqual(proof["native_legacy_ingress_parameters"], (0, 696, 7, 8, 2, 0))
        self.assertEqual(proof["native_legacy_egress_parameters"], (0, 603, 39, 18, 2, 0))
        self.assertTrue(proof["source_events_generated_in_fixture_only"])

    def test_story_flag_off_cannot_grant_kurt_progress(self):
        self.assertEqual(exercise_preview(azalea_story=False)["legacy_callback"], "BlueJohtoPilot.regional_resident")

    def test_wrong_or_duplicate_resident_refuses_candidate(self):
        for cases in ({"missing_service": True}, {"duplicate_service": True}):
            with self.subTest(cases=cases):
                with self.assertRaisesRegex(ValueError, "evento de serviço"):
                    exercise_preview(azalea_story=True, **cases)


if __name__ == "__main__":
    unittest.main()
