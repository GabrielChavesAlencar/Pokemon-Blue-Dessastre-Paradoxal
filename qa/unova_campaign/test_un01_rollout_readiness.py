import json
import unittest

from un01_rollout_readiness import MATRIX,PORTAL,ROOT,CANDIDATE,snapshot

class UnovaReadinessTest(unittest.TestCase):
    def mutate(self,path,fn):
        def read(p):
            raw=(ROOT/p).read_bytes()
            if p==path:
                d=json.loads(raw)
                fn(d)
                return json.dumps(d).encode()
            return raw
        return read

    def test_no_release_from_source_or_agent_check(self):
        _,r=snapshot()
        self.assertEqual(r["files_pinned"],4)
        self.assertEqual(r["public_verified_campaign_phases"],0)
        self.assertFalse(r["can_open_UN03"])

    def test_general_credit_is_not_permission(self):
        with self.assertRaisesRegex(ValueError,"credits cannot authorize"):
            snapshot(self.mutate(MATRIX,lambda d:d["assets"][0].update(release_allowed=True)))

    def test_b2w2_juniper_is_not_white_bw1(self):
        with self.assertRaisesRegex(ValueError,"Juniper"):
            snapshot(self.mutate(MATRIX,lambda d:d["juniper"].update(bw1_candidate=d["juniper"]["excluded"][0])))

    def test_portal_lacks_release_proof(self):
        with self.assertRaisesRegex(ValueError,"public bars"):
            snapshot(self.mutate(PORTAL,lambda d:d["native_playable_bar"].update(completed=1)))

    def test_striaton_reference_not_promoted(self):
        def change(d):
            next(item for item in d["maps"] if item["id"]==4066)["source"]="authored_opening"
        with self.assertRaisesRegex(ValueError,"do not mount"):
            snapshot(self.mutate(CANDIDATE,change))
