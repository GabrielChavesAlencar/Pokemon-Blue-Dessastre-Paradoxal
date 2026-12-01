import unittest

from qa.unified_campaign.johto_mapping import RemapBlocked
from qa.unified_campaign.windows_combined_gate import WIN_STAGING_SCHEMA, check_johto_placement


class WindowsGateTest(unittest.TestCase):
    def setUp(self):
        self.census=dict(schema=WIN_STAGING_SCHEMA,profile="disposable_combined_windows",
                         indexed=[1,276,604],physical=[1,276,604],referenced=[22],
                         additional_reservations=[377],legacy_johto=False,index_sha256="a"*64,
                         reference_review_complete=True,unresolved_refs=[])
        self.source=[604,605]

    def check(self, pairs, **update):
        return check_johto_placement(self.census|update,pairs,expected_source_ids=self.source)

    def test_screen_proposal_preserves_all_existing_maps(self):
        result=self.check([(604,374),(605,375)])
        self.assertEqual(result["mapping_count"],2)
        self.assertFalse(result["can_install"])
        self.assertEqual(result["allocations"],[])
        self.assertEqual(result["writes"],0)
        for slot,why in [(604,"occupied"),(609,"reserved"),(3,"reserved"),(700,"reserved"),
                         (452,"reserved"),(377,"reserved"),(22,"referenced")]:
            with self.subTest(slot=slot), self.assertRaisesRegex(RemapBlocked,why):
                self.check([(604,slot),(605,375)])

    def test_no_live_legacy_or_incomplete_reference_or_file_only_input(self):
        for change,why in [({"legacy_johto":True},"separate_migration"),
                           ({"profile":"active-game"},"scope"),
                           ({"physical":[1,276,604,374]},"orphaned"),
                           ({"unresolved_refs":["Map001/Event2"]},"unresolved"),
                           ({"reference_review_complete":False},"unresolved")]:
            with self.subTest(change=change), self.assertRaisesRegex(RemapBlocked,why):
                self.check([(604,374),(605,375)],**change)

    def test_proposal_must_cover_each_donor_map_once(self):
        for pairs in [[(604,374)],[(604,374),(605,374)],[(606,374),(605,375)]]:
            with self.subTest(pairs=pairs), self.assertRaises(RemapBlocked):
                self.check(pairs)
