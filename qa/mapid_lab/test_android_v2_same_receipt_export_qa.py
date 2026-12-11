"""Owned Android V2 resume boundary, all assets and save markers are synthetic."""
import json
from pathlib import Path
import unittest

from qa.mapid_lab import android_compiler_output_receipt as v2
from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import android_integrated_hoenn_candidate as hc
from qa.mapid_lab import android_integrated_termux_launcher as launcher
from qa.mapid_lab import test_android_compiler_output_receipt as typed
from qa.mapid_lab import test_android_integrated_candidate_publish as publishing
from qa.mapid_lab.android_integrated_compile_boundary import render

CORE = "3eff23e175cf2c3c3ce0223391536e33f116776e"
FOREIGN = "f" * 32


class OwnedV2Transition(unittest.TestCase):
    def setUp(self):
        self.fixture = f = publishing.ManualCandidatePublish()
        self.addCleanup(f.doCleanups)
        f.setUp()
        p = f.p
        base = p.base
        self.p, self.root, self.dest = p, base.root, f.dest
        base.source["revision"] = CORE
        scope = cr.record(cr.canonical_json(base.source))["sha256"]
        nonce = base.owner["nonce"]
        self.assertNotEqual(nonce, FOREIGN)
        before = {rel: cr.record(typed.sample(rel)) for rel in v2.STATIC_AUDITED}
        compiler, request, resolved = render(
            p.ordinary, sorted(cr.validate_source(base.source)), scope, nonce, before_outputs=before
        )
        self.assertEqual(self.root.name, resolved)
        base.owner.update(schema=2, scope_digest=scope, compiler=cr.record(compiler),
                          before_outputs=before)
        p.transport.update(before)
        for rel, raw in {
            cr.SOURCE: cr.canonical_json(base.source),
            cr.OWNER: cr.canonical_json(base.owner),
            cr.ARCHIVE: compiler,
            cr.REQUEST: request,
        }.items():
            base.put(rel, raw)
            p.transport[rel] = cr.record(raw)
        self.before = before
        self.outputs = {
            rel: base.artifacts[rel] if rel in base.artifacts else
                 typed.sample(rel, 2 if rel in v2.GEOGRAPHY_REQUIRED_CHANGE else 1)
            for rel in v2.STATIC_AUDITED
        }
        self.output = dict(schema=2, nonce=nonce, scope_digest=scope, counts=list(cr.COUNTS),
                           before_outputs_sha256=v2.validate_before(before),
                           files={rel: cr.record(self.outputs[rel]) for rel in v2.MANDATORY})
        self.valid_receipt = request + b"," + ",".join(map(str, cr.COUNTS)).encode("ascii")
        base.put(launcher.HANDOFF, cr.canonical_json(dict(
            schema=1, nonce=nonce, scope_digest=scope, file_count=len(p.transport),
            transport_sha256=cr.record(cr.canonical_json(p.transport))["sha256"])))
        for rel, raw in self.outputs.items():
            base.put(rel, raw)
        self.save_before = (self.root / base.save).read_bytes()
        self.stable_before = p.stable_save.read_bytes()
        self.handoff_before = (self.root / launcher.HANDOFF).read_bytes()

    def mark(self, output, receipt):
        base = self.p.base
        # Simulate the value that the launcher reads from the public receipt.
        # The private owner/transport remain fixed and independent.
        base.output = output
        base.put(cr.OUTPUT, cr.canonical_json(output))
        base.put(cr.RECEIPT, receipt)

    def check_sentinels(self):
        self.assertEqual((self.root / self.p.base.save).read_bytes(), self.save_before)
        self.assertEqual(self.p.stable_save.read_bytes(), self.stable_before)
        self.assertEqual((self.root / launcher.HANDOFF).read_bytes(), self.handoff_before)
        self.assertFalse((self.dest / self.p.base.save).exists())
        self.assertFalse((self.fixture.shared / (hc.PREFIX + FOREIGN)).exists())

    def test_stale_current_or_neighbor_receipt_never_exports(self):
        other = self.fixture.shared / (launcher.PREFIX + FOREIGN)
        (other / "Data").mkdir(parents=True)
        stale_output = dict(self.output, nonce=FOREIGN)
        stale_marker = FOREIGN.encode("ascii") + self.valid_receipt[32:]
        (other / cr.OUTPUT).write_bytes(cr.canonical_json(stale_output))
        (other / cr.RECEIPT).write_bytes(stale_marker)
        for rel in (cr.OUTPUT, cr.RECEIPT):
            (self.root / rel).unlink()
        self.assertEqual(launcher.status(self.fixture.shared, self.p.base.owner),
                         ("open_joiplay", self.root))
        self.assertFalse(self.dest.exists())

        for output, receipt, error in (
            (stale_output, self.valid_receipt, "output receipt does not match the owned build"),
            (self.output, stale_marker, "attested file digest differs"),
        ):
            with self.subTest(stale_output=output["nonce"] == FOREIGN):
                self.mark(output, receipt)
                # A file's presence is a prompt to verify, never proof of compilation.
                self.assertEqual(launcher.status(self.fixture.shared, self.p.base.owner),
                                 ("compile_output_unverified", self.root))
                with self.assertRaisesRegex(ValueError, error):
                    self.fixture.publish()
                self.assertFalse(self.dest.exists())
                self.assertEqual(list(self.fixture.state.iterdir()), [])
                self.check_sentinels()
        self.assertEqual((other / cr.RECEIPT).read_bytes(), stale_marker)

    def test_current_v2_receipt_materializes_one_separate_verify_and_resume_is_noop(self):
        self.mark(self.output, self.valid_receipt)
        seen = []
        self.assertEqual(launcher.status(self.fixture.shared, self.p.base.owner),
                         ("compile_output_unverified", self.root))
        result = self.fixture.publish(lambda name, size: seen.append(name))
        owner = self.p.base.owner
        self.assertGreater(result["bytes_appended"], 0)
        self.assertEqual(seen[-2:], ["Game.exe", hc.READY])
        self.assertEqual(result["entrypoint"], self.dest / "Game.exe")
        self.assertTrue(result["manual_verification_only"])
        self.assertFalse(result["native_play_verified"] or result["stable_installed"])
        ready = (self.dest / hc.READY).read_bytes()
        self.assertEqual(json.loads(ready), dict(schema=1, nonce=owner["nonce"],
                                             scope_digest=owner["scope_digest"]))
        profile = json.loads((self.dest / "mkxp.json").read_bytes())
        self.assertEqual(profile["dataPathApp"], "Android Verificacao " + owner["nonce"])
        for rel in (cr.OUTPUT, cr.RECEIPT, cr.REQUEST, cr.ENGINE_REQUEST):
            self.assertFalse((self.dest / rel).exists())
        self.assertEqual(self.fixture.publish()["bytes_appended"], 0)
        self.assertEqual((self.dest / hc.READY).read_bytes(), ready)
        self.check_sentinels()
