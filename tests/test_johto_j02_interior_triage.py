"""J02 protected evidence regression on the actual preview source."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
import johto_j02_interior_triage as j02
from johto_visual import AZALEA_EXISTING_SERVICES, CHERRYGROVE_BUSINESSES, CHERRYGROVE_HOUSES, NEW_MAPS, REGIONAL_INTERIORS


class JohtoJ02InteriorTests(unittest.TestCase):
    def setUp(self):
        self.code = {path: (ROOT / path).read_bytes() for path in j02.REVIEWED}

    def audit(self):
        return j02.catalog(self.code, NEW_MAPS, CHERRYGROVE_BUSINESSES,
                           CHERRYGROVE_HOUSES, REGIONAL_INTERIORS, AZALEA_EXISTING_SERVICES)

    def test_exact_classification_keeps_kurt_rejects_generic_allocations(self):
        data = self.audit()
        self.assertEqual(data["reviewed_legacy_interiors"], 18)
        self.assertEqual(data["generic_no_new_map"], 11)
        rows = {e["legacy_map_id"]: e for e in data["interiors"]}
        self.assertEqual(rows[696]["candidate_status"], "mission_and_item_candidate")
        self.assertEqual(rows[696]["label"], "Casa de Kurt")
        self.assertEqual(rows[682]["candidate_status"], "named_story_review_no_new_map")
        self.assertEqual(sum(x["candidate_status"] == "essential_service_candidate" for x in rows.values()), 5)
        self.assertTrue(all(not r["approved_to_allocate_or_mount"] for r in rows.values()))
        self.assertFalse(data["distribution_approved"])
        self.assertFalse(data["can_install"])
        self.assertTrue(data["historical_ids_unchanged"])

    def test_modified_source_blob_never_silently_drops_new_story_events(self):
        self.code[j02.PILOT] += b" # renewed source"
        with self.assertRaisesRegex(ValueError, "fonte J02 mudou"):
            self.audit()

    def test_strict_dialogue_check_rejects_an_item_and_runtime_interpolation(self):
        for line in ('pbReceiveItem(:POTION)', 'pbMessage(_INTL("#{claim_item}"))'):
            body = "  def self.neighbor\n    " + line + "\n  end\n"
            self.assertFalse(j02.only_dialogue(body, "neighbor"))


if __name__ == "__main__":
    unittest.main()
