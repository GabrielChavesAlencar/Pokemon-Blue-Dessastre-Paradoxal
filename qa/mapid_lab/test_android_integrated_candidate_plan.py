"""Source-only verification copy planner; no Android/gameplay claims."""
from pathlib import Path
import json
import unittest

from qa.mapid_lab import android_integrated_candidate_plan as cp
from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import android_integrated_hoenn_candidate as hc
from qa.mapid_lab import android_integrated_postcompile_plan as pp
from qa.mapid_lab import test_android_integrated_postcompile_plan as pt
from qa.mapid_lab import test_android_integrated_compile_receipt as fixture


class CandidatePlan(unittest.TestCase):
    def setUp(self):
        self.p = p = pt.PostcompilePlan()
        self.addCleanup(p.doCleanups)
        p.setUp()
        self.final = p.base.space / (hc.PREFIX + fixture.NONCE)
        data = {"Game.exe": b"synthetic Game.exe", "Graphics/Characters/Object_Ball.png": b"synthetic ball",
                "Graphics/Characters/NPC_RSE_Mom.png": b"synthetic Mom"}
        for file, value in data.items():
            p.base.put(file, value)
            p.transport[file] = cr.record(value)
        p.base.put(pp.HANDOFF, cr.canonical_json({"schema": 1, "nonce": fixture.NONCE,
            "scope_digest": p.base.owner["scope_digest"], "file_count": len(p.transport),
            "transport_sha256": cr.record(cr.canonical_json(p.transport))["sha256"]}))

    def describe(self, dest=None):
        p = self.p
        return cp.describe_candidate(
            Path(__file__).resolve().parents[2], p.base.root, self.final if dest is None else dest,
            expected_source=p.base.source, expected_owner=p.base.owner, expected_transport=p.transport,
            expected_output=p.base.output, hoenn_preimages={}, original_archive=p.original,
            ordinary_archive=p.ordinary,
        )

    def test_plan_builds_only_isolated_manual_verification(self):
        before = self.p.snapshot()
        plan, blobs = self.describe()
        self.assertTrue(plan["plan_only"] and plan["requires_native_play"])
        self.assertFalse(plan["publishable"] or plan["hoenn_start_authorized"] or plan["native_gameplay_verified"])
        self.assertEqual(set(blobs), {cr.ARCHIVE, "mkxp.json", hc.STAMP, hc.PROVIDER})
        self.assertEqual(plan["target"], str(self.final))
        self.assertEqual(plan["save_profile"], "Android Verificacao " + fixture.NONCE)
        self.assertEqual(json.loads(blobs[hc.STAMP])["files"]["mkxp.json"], cr.record(blobs["mkxp.json"])["sha256"])
        self.assertNotIn(cr.REQUEST, plan["files"])
        self.assertIn(b"bind_android_candidate!", blobs[hc.PROVIDER])
        self.assertEqual(plan["files"][cr.ARCHIVE]["sha256"], cr.record(blobs[cr.ARCHIVE])["sha256"])
        self.assertFalse(self.final.exists())
        self.assertEqual(before, self.p.snapshot())

    def test_refuses_stable_target_or_wrong_nonce(self):
        for target in (self.p.target, self.final.with_name(hc.PREFIX + "f" * 32),
                       self.final.parent / "elsewhere" / self.final.name):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "separate sibling"):
                self.describe(target)
            self.assertFalse(self.final.exists())

    def test_refuses_mom_sprite_change_not_bound_to_transport(self):
        self.p.base.put("Graphics/Characters/NPC_RSE_Mom.png", b"wrong")
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.describe()
        self.assertFalse(self.final.exists())


if __name__ == "__main__":
    unittest.main()
