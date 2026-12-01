import unittest

from qa.unified_campaign.windows_installed_census import summarize


class InstalledCensusTests(unittest.TestCase):
    def setUp(self):
        self.before = {"indexed": [1, 2], "physical": [1, 2],
                       "map_sha256": {1: "a", 2: "b"}}
        self.after = {"indexed": [1, 2, 604], "physical": [1, 2, 604],
                      "index_sha256": "c", "map_sha256": {1: "a", 2: "z", 604: "f"}}
        self.owners = {"inventory": {"index_sha256": "c"}, "maps": [{
            "id": 604, "ownership": "receipt_hash_match", "receipt_hash_matched": ["Kanto"],
        }], "receipt_errors": {}, "declared_overlap": [604, 605], "receipt_evidence": {}}
        self.refs = {"index_sha256": "c", "missing_targets": [3, 605],
                     "reference_counts": {}, "unresolved_refs": {"dynamic": {"count": 1}}}

    def report(self):
        return summarize(self.before, self.after, self.owners, self.refs, "0" * 40)

    def test_actual_differences_and_ownership_without_allocation(self):
        result = self.report()
        self.assertEqual(result["base_map_count"], 2)
        self.assertEqual(result["added_map_ids"], [604])
        self.assertEqual(result["original_maps_changed"], [2])
        self.assertEqual(result["kanto_owned_ids"], [604])
        self.assertEqual(result["missing_reference_targets"], [3, 605])
        self.assertFalse(result["can_install"])
        self.assertFalse(result["reference_review_complete"])
        self.assertEqual(result["allocations"], [])

    def test_refuses_mismatch_or_removal(self):
        self.after["physical"].pop()
        with self.assertRaisesRegex(ValueError, "divergem"):
            self.report()
        self.after.update(indexed=[1, 604], physical=[1, 604])
        with self.assertRaisesRegex(ValueError, "originais"):
            self.report()

    def test_refuses_changed_index_and_unproven_ownership(self):
        self.refs["index_sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "mudou"):
            self.report()
        self.refs["index_sha256"] = "c"
        self.owners["maps"][0]["receipt_hash_matched"] = ["Johto"]
        with self.assertRaisesRegex(ValueError, "Recibo Kanto"):
            self.report()
