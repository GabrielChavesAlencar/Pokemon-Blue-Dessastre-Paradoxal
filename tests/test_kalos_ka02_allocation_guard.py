import copy
import unittest

from qa.kalos_ka02_allocation_guard import review_proposal

class KalosProposalGateTests(unittest.TestCase):
    def setUp(self):
        self.rev = {"WINDOWS": "1"*40, "ANDROID": "2"*40}
        self.receipts = {
            channel: {"revision": sha, "claims_review_complete": True, "target_review_complete": True,
                "maps": [7], "mapinfos": [7], "published": [7],
                "active_claims": [], "static_targets": [], "dynamic_targets": []}
            for channel, sha in self.rev.items()
        }
        self.args = {"symbols": ["A", "B"], "proposal": {"A": 310, "B": 311},
                     "receipts": self.receipts, "expected_revisions": self.rev}

    def test_synthetic_success_never_reserves(self):
        self.assertEqual(review_proposal(**self.args),
                         {"decision": "PROPOSAL_ONLY", "reserved": False, "native_approved": False})

    def test_rejects_cross_branch_and_dynamic_overlap(self):
        for field in ("active_claims", "dynamic_targets", "static_targets"):
            with self.subTest(field=field):
                args = copy.deepcopy(self.args)
                args["receipts"]["ANDROID"][field] = [311]
                with self.assertRaisesRegex(ValueError,"conflicting"):
                    review_proposal(**args)

    def test_rejects_duplicates_current_claims_and_protected_ranges(self):
        for value, cause in ((310,"Duplicate"), (518,"conflicting"), (3,"conflicting"), (1000,"Unexpected")):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError,cause):
                review_proposal(**{**self.args, "proposal":{"A":310,"B":value}})

    def test_rejects_one_platform_stale_or_partial_proof(self):
        for key, value in (("revision","3"*40), ("target_review_complete",False), ("mapinfos",[])):
            with self.subTest(key=key):
                args=copy.deepcopy(self.args)
                args["receipts"]["WINDOWS"][key]=value
                with self.assertRaises(ValueError):
                    review_proposal(**args)
        args=copy.deepcopy(self.args)
        del args["receipts"]["ANDROID"]
        with self.assertRaisesRegex(ValueError,"Both"):
            review_proposal(**args)
