import unittest
from qa.unified_campaign.cross_channel_id_budget import summarize


class CrossChannelBudgetTest(unittest.TestCase):
    def test_cross_platform_union_and_known_exclusions(self):
        w={"indexed":[7,604],"physical":[7,604],"kanto_owned_ids":[604],"missing_reference_targets":[3,10]}
        result=summarize(w,[7,9,604],[604],{"missing_targets":[3,11]})
        self.assertEqual(result["union_map_id_count"],3)
        self.assertEqual(result["android_only_count"],1)
        self.assertEqual(result["upper_bound_after_known_exclusions"],433)
        self.assertEqual(result["allocations"],[])
        self.assertFalse(result["reference_review_complete"])

    def test_orphan_map_rejected(self):
        w={"indexed":[7,604],"physical":[7],"kanto_owned_ids":[604],"missing_reference_targets":[]}
        with self.assertRaisesRegex(ValueError,"consistentes"):
            summarize(w,[7],[7],{"missing_targets":[]})
