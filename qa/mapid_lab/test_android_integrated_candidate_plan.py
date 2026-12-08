"""Source-only verification copy planner; no Android/gameplay claims."""
from pathlib import Path
import json
import unittest

from qa.mapid_lab import android_integrated_candidate_plan as cp
from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import android_integrated_compile_handoff as handoff
from qa.mapid_lab import android_integrated_hoenn_candidate as hc
from qa.mapid_lab import android_integrated_postcompile_plan as pp
from qa.mapid_lab import test_android_integrated_postcompile_plan as pt
from qa.mapid_lab import test_android_integrated_compile_receipt as fixture


class CandidatePlan(unittest.TestCase):
    def setUp(self, *, runtime=True):
        self.p = p = pt.PostcompilePlan()
        self.addCleanup(p.doCleanups)
        p.setUp(runtime=runtime)
        self.final = p.base.space / (hc.PREFIX + fixture.NONCE)
        data = {"Graphics/Characters/Object_Ball.png": b"synthetic ball",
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
        self.assertTrue(cr.KANTO_RUNTIME <= plan["files"].keys())
        for rel in cr.KANTO_RUNTIME:
            self.assertEqual(plan["files"][rel]["sha256"], self.p.base.source["files"][rel]["sha256"])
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


    def test_fresh_scope_exports_exact_kanto_paths_without_blanking_denylist(self):
        required = handoff.spec(self.p.base.source, self.p.base.owner)
        for rel in cr.KANTO_RUNTIME:
            with self.subTest(rel=rel):
                self.assertTrue(handoff.allowed(rel, required))
                self.assertEqual(required[rel], self.p.transport[rel])
                if rel.startswith("Data/"):
                    self.assertFalse(handoff.allowed(rel, set()))
        self.assertFalse(handoff.allowed("Data/blue-kanto-unverified.dat", required))

    def test_missing_source_pin_and_mutated_or_linked_proof_refuse_candidate(self):
        rows = self.p.base.source["files"]
        for rel in (p for p in cr.KANTO_RUNTIME if p.startswith("Data/")):
            with self.subTest(rel=rel):
                original = rows.pop(rel)
                try:
                    with self.assertRaisesRegex(ValueError, "lacks Kanto runtime"):
                        cr.validate_source(self.p.base.source)
                finally:
                    rows[rel] = original
        rel = cr.KANTO_READY
        original = (self.p.base.root / rel).read_bytes()
        self.p.base.put(rel, original.replace(b"182", b"181"))
        with self.assertRaisesRegex(ValueError, "attested file digest differs"):
            self.describe()
        path = self.p.base.root / rel
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            self.describe()
        same = self.p.base.space / "same-ready.txt"
        same.write_bytes(original)
        path.symlink_to(same)
        with self.assertRaises(OSError):
            self.describe()
        self.assertFalse(self.final.exists())

    def test_registry_preimage_and_boot_anchor_must_agree(self):
        source = self.p.base.source
        inputs = {rel: (self.p.base.root / rel).read_bytes() for rel in
                  cr.KANTO_MARKERS | {source["plugin_bindings"]["region_start"]["source"]}}
        cr.verify_kanto_runtime(source, inputs)
        with self.assertRaisesRegex(ValueError, "canonical spawn"):
            cr.verify_kanto_runtime(source, {**inputs, cr.KANTO_READY: b"BLUE_KANTO_READY_V1,182,8\n"})
        owner = source["plugin_bindings"]["region_start"]["source"]
        with self.assertRaisesRegex(ValueError, "rendered owned registry"):
            cr.verify_kanto_runtime(source, {**inputs, owner: inputs[owner].replace(b'"7"=>7', b'"7"=>8')})
        with self.assertRaisesRegex(ValueError, "rendered reindexed"):
            cr.verify_kanto_runtime(source, {**inputs, owner: b"# legacy runtime"})

    def test_old_schema_remains_auditable_but_refuses_manual_export(self):
        other = CandidatePlan()
        self.addCleanup(other.doCleanups)
        other.setUp(runtime=False)
        before = other.p.snapshot()
        self.assertEqual(other.p.plan()["maps_indexed"], 991)
        with self.assertRaisesRegex(ValueError, "Oficina anterior sem a prova Kanto"):
            other.describe()
        self.assertEqual(other.p.snapshot(), before)
        self.assertFalse(other.final.exists())


if __name__ == "__main__":
    unittest.main()
