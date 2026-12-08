"""Exercise a full 164-map repair checkpoint in a disposable Linux directory."""
import ast
import base64
from hashlib import sha1
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import android_integrated_compile_handoff as hand
from qa.mapid_lab import android_native_keep_transfers_retry as recovery
from qa.mapid_lab.android_integrated_no_json_session import scoped_identity
from qa.mapid_lab.android_integrated_no_json_upgrade import handoff
from qa.mapid_lab.android_joiplay_anchored_directory import rebind_exact_archive
from qa.mapid_lab.android_joiplay_digest_retry_transaction import MAPS
from qa.mapid_lab.android_joiplay_sos_native_merge_archive import seal_merged_archive
from qa.mapid_lab.android_native_regional_pbs import PATHS
from qa.mapid_lab.android_native_regional_pbs_archive import patch_regional_archive
from qa.mapid_lab.android_native_stable_output import patch_stable_output
from qa.mapid_lab.android_native_stable_retry import EXPECTED, require_known_stopped_output
from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED
from qa.mapid_lab.test_android_compiler_output_receipt import sample
from qa.mapid_lab.test_android_integrated_postcompile_v2 import OwnedCompilerV2


class TestMeasuredTransferRecovery(unittest.TestCase):
    def test_full_transfer_set_survives_loss_mid_write(self):
        fixture = OwnedCompilerV2()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        b = fixture.f.base
        nonce = b.owner["nonce"]
        old = seal_merged_archive(rebind_exact_archive((b.root/cr.ARCHIVE).read_bytes(),nonce),nonce)
        for p in PATHS:
            if p not in fixture.f.transport:
                b.put(p, ("fixture regional " + p).encode())
                fixture.f.transport[p] = cr.record((b.root/p).read_bytes())
        imports = {p:fixture.f.transport[p] for p in PATHS}
        initial, archive = patch_regional_archive(b.source,dict(b.owner,compiler=cr.record(old)),old,imports)
        token = hand.scope_bytes(initial)
        owner_blob = cr.canonical_json(initial)
        ledger = dict(fixture.f.transport,**{cr.ARCHIVE:cr.record(archive),cr.OWNER:cr.record(owner_blob)})
        b.put(cr.ARCHIVE,archive)
        b.put(cr.OWNER,owner_blob)
        b.put(hand.HANDOFF,handoff(initial,ledger))
        for path in (cr.RECEIPT,cr.OUTPUT,cr.ENGINE_REQUEST):
            (b.root/path).unlink(missing_ok=True)
        b.put(cr.STAGE,b"geography")
        b.put(cr.ERROR,(b"Section404:317:in `block (2 levels) in mainFunctionDebug': "
                       b"Android output changed: Data/messages_game.dat (RuntimeError)\n"
                       b"\tfrom Section404:309:in `open'\n"))
        for path in STATIC_AUDITED:
            b.put(path,sample(path,2))
        rendered = {path:cr.record((b.root/path).read_bytes()) for path in EXPECTED}
        preimages = {f"Data/Map{i:03}.rxdata":b.files[f"Data/Map{i:03}.rxdata"]
                     for i in range(1,165)}
        postimages = {p:raw+b"fixture transfer conversion" for p,raw in preimages.items()}
        measured = {p:dict(before=cr.record(raw),after=cr.record(postimages[p]))
                    for p,raw in preimages.items()}
        for path,raw in postimages.items():
            b.put(path,raw)

        download = b.space/"Download"
        download.mkdir()
        public = download/b.root.name
        shutil.move(b.root,public)
        private = b.space/"private"/public.name
        private.mkdir(parents=True)
        for p,meta in ledger.items():
            if p==cr.ENGINE_REQUEST:
                raw = b"compile"
            elif p in MAPS or p in preimages:
                raw = b.files[p]
            elif p in STATIC_AUDITED:
                raw = sample(p)
            else:
                raw = (public/p).read_bytes()
            self.assertEqual(cr.record(raw),meta,p)
            (private/p).parent.mkdir(parents=True,exist_ok=True)
            (private/p).write_bytes(raw)

        parent = b.space/"state"
        parent.mkdir(mode=0o700)
        with hand.absolute_dir(private) as src, hand.absolute_dir(download) as root, \
                hand.absolute_dir(public) as pub, hand.private_lock(parent,nonce) as jf:
            hand.state_write(jf,dict(schema=1,inventory=cr.record(cr.canonical_json(ledger))["sha256"],
                        next=len(hand.order(ledger)),current=None,**scoped_identity(src,root,pub)))
        save = public/b.save
        saved = save.read_bytes()
        half = list(preimages)[81]
        last = list(preimages)[-1]

        def power_loss(loc,path):
            if loc=="public" and path==half:
                raise InterruptedError("simulated power loss during authored map reset")

        def patch_main_fixture(source, owner, raw, observed):
            return patch_stable_output(source,owner,raw)

        with patch.object(recovery,"checked_ledger",return_value=measured), \
             patch.object(recovery,"patch_archive",side_effect=patch_main_fixture), \
             patch.object(recovery,"require_known_stopped_output",
                          side_effect=lambda o,p:require_known_stopped_output(o,p,rendered)):
            opts = dict(source=b.source, owner=initial, observed=b"synthetic measured preimages")
            (public/last).write_bytes(b"unrecognized user change")
            with self.assertRaisesRegex(ValueError,"unknown authored transfer state"):
                recovery.migrate(private,download,parent,**opts)
            self.assertEqual((public/cr.REQUEST).read_bytes(),token)
            self.assertFalse(list(parent.glob("*/"+recovery.LEASE)))
            (public/last).write_bytes(postimages[last])

            with self.assertRaises(InterruptedError):
                recovery.migrate(private,download,parent,checkpoint=power_loss,**opts)
            self.assertFalse((public/cr.REQUEST).exists())
            self.assertFalse((public/cr.ENGINE_REQUEST).exists())
            self.assertEqual((public/half).read_bytes(),preimages[half])
            self.assertEqual((public/last).read_bytes(),postimages[last])
            self.assertTrue(recovery.migrate(private,download,parent,**opts))
            self.assertEqual({p:(public/p).read_bytes() for p in preimages},preimages)
            self.assertEqual((public/cr.REQUEST).read_bytes(),token)
            self.assertEqual((public/cr.ENGINE_REQUEST).read_bytes(),b"compile")
            self.assertFalse((public/cr.RECEIPT).exists())
            self.assertFalse((public/cr.OUTPUT).exists())
            self.assertFalse((public/cr.ERROR).exists())
            self.assertEqual(save.read_bytes(),saved)
            self.assertEqual(fixture.f.stable_save.read_bytes(),b"disposable stable save")
            self.assertEqual(len(list(parent.glob("*/"+recovery.LEASE))),1)
            opts["owner"] = json.loads((private/cr.OWNER).read_bytes())
            self.assertFalse(recovery.migrate(private,download,parent,**opts))

    def test_standalone_bundle_resolves_exact_modules_and_evidence(self):
        repo = Path(__file__).resolve().parents[2]
        path = repo/"downloads/android-mapid/REPARAR-TRANSICOES-MAPID-ANDROID.py"
        spec = importlib.util.spec_from_file_location("sealed_transfer_repair",path)
        bundle = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bundle)
        ast.parse(bundle.RUNNER)
        for n in ("android_native_keep_transfers.py","android_native_keep_transfers_archive.py",
                  "android_native_keep_transfers_retry.py","android_joiplay_digest_retry_session.py",
                  "android_poco_native_transfer_observation.json"):
            blob, encoded = bundle.PATCHES[n]
            raw = base64.b64decode(encoded,validate=True)
            self.assertEqual(sha1(f"blob {len(raw)}".encode() + b"\x00" + raw).hexdigest(),blob)
            self.assertEqual(raw,(Path(__file__).parent/n).read_bytes())
        self.assertIn("resume_prepared=True",bundle.RUNNER)
        self.assertIn('retry = sys.modules[package + "android_native_keep_transfers_retry"]',bundle.RUNNER)
        self.assertIn("launcher.export_manual_candidate=refuse_unverified_export",bundle.RUNNER)
        self.assertNotIn("RECEIPT.write",bundle.RUNNER)
        with tempfile.TemporaryDirectory() as t:
            bundle.materialize_patch(Path(t))
            self.assertEqual(
                (Path(t)/"qa/mapid_lab/android_poco_native_transfer_observation.json").read_bytes(),
                (Path(__file__).parent/"android_poco_native_transfer_observation.json").read_bytes())
