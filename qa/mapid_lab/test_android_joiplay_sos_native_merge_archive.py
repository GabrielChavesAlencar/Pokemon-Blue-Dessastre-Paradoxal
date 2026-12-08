from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase

from qa.mapid_lab.android_integrated_compile_boundary import REQUEST
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE,record,validate_compiler_archive
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_joiplay_anchored_directory import ruby_identity,rebind_exact_archive
from qa.mapid_lab.android_joiplay_sos_native_merge_archive import seal_merged_archive
from qa.mapid_lab.test_android_integrated_postcompile_v2 import OwnedCompilerV2


class MergeArchive(TestCase):
    def test_owned_retry_uses_merged_pbs_without_reimport(self):
        owned=OwnedCompilerV2()
        self.addCleanup(owned.doCleanups)
        owned.setUp()
        b=owned.f.base
        nonce=b.owner["nonce"]
        anchored=rebind_exact_archive((b.root/ARCHIVE).read_bytes(),nonce)
        fixed=seal_merged_archive(anchored,nonce)
        validate_compiler_archive(fixed,dict(b.owner,compiler=record(fixed)))
        main=next(code.decode() for _,title,code in entries(fixed) if title==b"Main")
        where=main.index("    # BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1")
        end=main.index("    Compiler.main",where)
        self.assertLess(main.index("PluginManager.runPlugins"),where)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            stage=root/f"BlueMapID-Android-Compile-{nonce}"
            for rel in (REQUEST,HANDOFF):
                (stage/rel).parent.mkdir(parents=True,exist_ok=True)
                (stage/rel).write_bytes(b"contract")
            (stage/"test.rb").write_text("""
module Compiler
  def self.modify_pbs_file_contents_before_compiling
    raise 'must not repeat the optional merge'
  end
  def self.compile_pokemon
    :still_compiles
  end
end
"""+main[where:end].replace(ruby_identity(nonce),ruby_identity(nonce,root))+"""
raise unless Compiler.modify_pbs_file_contents_before_compiling.nil?
raise unless Compiler.compile_pokemon==:still_compiles
""",encoding="utf-8")
            subprocess.run(["ruby","test.rb"],cwd=stage,check=True,timeout=10)


class DigestRetry(TestCase):
    def test_replaces_only_exact_old_writer_and_preserves_sos_seal(self):
        import re
        from unittest.mock import patch
        from qa.mapid_lab import android_compiler_output_receipt as emitter
        from qa.mapid_lab.android_joiplay_digest_retry_plan import upgrade_archive

        current_render = emitter.render_output_attestation

        def historic(*args):
            body = current_render(*args).removeprefix(emitter.PORTABLE_SHA256_RUBY).removeprefix("\n")
            body = re.sub(r'make_sha256.call.update\((.*)\)\.hexdigest',
                          r'Digest::SHA256.hexdigest(\1)', body)
            return '      require "digest"\n' + body.replace(
                "sha = make_sha256.call", "sha = Digest::SHA256.new")

        owned = OwnedCompilerV2()
        self.addCleanup(owned.doCleanups)
        with patch.object(emitter, "render_output_attestation", historic):
            owned.setUp()
        base = owned.f.base
        old = seal_merged_archive(rebind_exact_archive(
            (base.root/ARCHIVE).read_bytes(), base.owner["nonce"]), base.owner["nonce"])
        self.assertIn(b'      require "digest"\n      raise "invalid geography counts',
                      next(row[2] for row in entries(old) if row[1] == b"Main"))
        owner = dict(base.owner, compiler=record(old))
        new_owner, new = upgrade_archive(base.source, owner, old)
        self.assertEqual(new_owner, dict(owner, compiler=record(new)))
        self.assertEqual([a[1] for a,b in zip(entries(old),entries(new)) if a != b],[b"Main"])
        main = next(row[2] for row in entries(new) if row[1] == b"Main")
        self.assertIn(b"# BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1", main)
        self.assertIn(emitter.PORTABLE_SHA256_RUBY.encode(), main)
        with self.assertRaisesRegex(ValueError, "unowned"):
            upgrade_archive(base.source, owner, new)
        with self.assertRaisesRegex(ValueError, "historical receipt block differs"):
            upgrade_archive(base.source, new_owner, new)

    def test_matches_missing_digest_only_after_geography(self):
        from qa.mapid_lab.android_joiplay_digest_retry_plan import stopped_after_geography
        failure = (b"Section404:86:in \x60mainFunctionDebug': uninitialized constant Digest (NameError)\n"
                   b"\tfrom Section404:20:in \x60mainFunction'\n")
        stopped_after_geography(b"geography", failure, None, None, None)
        for stage, error, receipt, output, engine in (
            (b"compiler", failure, None, None, None),
            (b"geography", failure.replace(b"Digest",b"JSON"), None, None, None),
            (b"geography", failure, b"receipt present", None, None),
            (b"geography", failure, None, b"partial attestation", None),
            (b"geography", failure, None, None, b"compile"),
        ):
            with self.assertRaises(ValueError):
                stopped_after_geography(stage, error, receipt, output, engine)


    def test_disk_retry_survives_interruption_without_touching_saves(self):
        import os
        import re
        import shutil
        from unittest.mock import patch
        from qa.mapid_lab import android_compiler_output_receipt as emitter
        from qa.mapid_lab import android_integrated_compile_handoff as hand
        from qa.mapid_lab import android_integrated_compile_receipt as cr
        from qa.mapid_lab.android_integrated_no_json_upgrade import handoff
        from qa.mapid_lab.android_integrated_no_json_session import scoped_identity
        from qa.mapid_lab.android_joiplay_digest_retry_transaction import MAPS
        from qa.mapid_lab.android_joiplay_digest_retry_session import migrate
        from qa.mapid_lab.test_android_compiler_output_receipt import sample

        render = emitter.render_output_attestation

        def historic(*args):
            body = render(*args).removeprefix(emitter.PORTABLE_SHA256_RUBY).removeprefix("\n")
            return '      require "digest"\n' + re.sub(
                r'make_sha256.call.update\((.*)\)\.hexdigest', r'Digest::SHA256.hexdigest(\1)', body
            ).replace("sha = make_sha256.call", "sha = Digest::SHA256.new")

        fixture = OwnedCompilerV2()
        self.addCleanup(fixture.doCleanups)
        with patch.object(emitter,"render_output_attestation",historic):
            fixture.setUp()
        b = fixture.f.base
        nonce = b.owner["nonce"]
        old = seal_merged_archive(rebind_exact_archive((b.root/ARCHIVE).read_bytes(),nonce),nonce)
        initial = dict(b.owner,compiler=record(old))
        token = hand.scope_bytes(initial)
        cr_blob = cr.canonical_json(initial)
        b.put(ARCHIVE,old)
        b.put(cr.OWNER,cr_blob)
        ledger = dict(fixture.f.transport, **{ARCHIVE:record(old),cr.OWNER:record(cr_blob)})
        b.put(HANDOFF,handoff(initial,ledger))
        for rel in (cr.RECEIPT,cr.OUTPUT):
            (b.root/rel).unlink()
        b.put(cr.STAGE,b"geography")
        b.put(cr.ERROR, b"Section404:86:in \x60mainFunctionDebug': uninitialized constant Digest (NameError)\n"
                        b"\tfrom Section404:20:in \x60mainFunction'\n")
        for p in emitter.PAIR:
            b.put(p,sample(p))
        (b.root/cr.ENGINE_REQUEST).unlink(missing_ok=True)

        download = b.space/"Download"
        download.mkdir()
        public = download/b.root.name
        shutil.move(b.root,public)
        private = b.space/"private"/public.name
        private.mkdir(parents=True)
        for p,meta in ledger.items():
            if p == cr.ENGINE_REQUEST:
                raw = b"compile"
            elif p in MAPS:
                raw = b.files[p]
            elif p == "Data/types.dat":
                raw = sample(p)
            else:
                raw = (public/p).read_bytes()
            self.assertEqual(record(raw),meta,p)
            (private/p).parent.mkdir(parents=True,exist_ok=True)
            (private/p).write_bytes(raw)

        state_parent = b.space/"state"
        state_parent.mkdir(mode=0o700)
        with hand.absolute_dir(private) as src, hand.absolute_dir(download) as root, \
                hand.absolute_dir(public) as pub, hand.private_lock(state_parent,nonce) as jf:
            state = dict(schema=1,inventory=record(cr.canonical_json(ledger))["sha256"],
                         next=len(hand.order(ledger)),current=None,**scoped_identity(src,root,pub))
            hand.state_write(jf,state)
        protected = public/b.save
        snapshot = protected.read_bytes()

        def interrupt(location,path):
            if location == "private" and path == ARCHIVE:
                raise InterruptedError("fixture power loss")
        opts = dict(source=b.source,owner=initial)
        with self.assertRaises(InterruptedError):
            migrate(private,download,state_parent,checkpoint=interrupt,**opts)
        self.assertFalse((public/REQUEST).exists())
        self.assertTrue(migrate(private,download,state_parent,**opts))
        self.assertEqual((public/REQUEST).read_bytes(),token)
        self.assertEqual((public/cr.ENGINE_REQUEST).read_bytes(),b"compile")
        self.assertFalse((public/cr.ERROR).exists())
        self.assertEqual(protected.read_bytes(),snapshot)
        for p in MAPS:
            self.assertEqual((public/p).read_bytes(),b.files[p])
        import json
        opts["owner"] = json.loads((private/cr.OWNER).read_bytes())
        self.assertFalse(migrate(private,download,state_parent,**opts))


    def test_digest_bundle_loads_exact_offline_overlay_without_dispatching(self):
        import ast
        import base64
        import importlib.util
        from hashlib import sha1
        root = Path(__file__).resolve().parents[2]
        bundle = root/"downloads/android-mapid/REPARAR-DIGEST-MAPID-ANDROID.py"
        spec = importlib.util.spec_from_file_location("digest_fixture_bundle",bundle)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        ast.parse(module.RUNNER)
        for name in ("android_joiplay_digest_retry_plan", "android_joiplay_digest_retry_transaction",
                     "android_joiplay_digest_retry_session", "android_compiler_output_receipt"):
            filename = name+".py"
            checksum, encoded = module.PATCHES[filename]
            raw = base64.b64decode(encoded,validate=True)
            self.assertEqual(raw,(Path(__file__).parent/filename).read_bytes())
            self.assertEqual(sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest(),checksum)
        self.assertIn("resume_prepared=True",module.RUNNER)
        self.assertIn('retry = sys.modules[package + "android_joiplay_digest_retry_session"]',module.RUNNER)
        self.assertNotIn("original=launcher.plain", module.RUNNER)


    def test_digest_verify_dispatch_never_replays_sos_retry(self):
        import ast
        import importlib.util
        from types import SimpleNamespace
        from unittest.mock import Mock
        root = Path(__file__).resolve().parents[2]
        spec = importlib.util.spec_from_file_location("digest_verify_fixture",
            root/"downloads/android-mapid/VERIFICAR-DIGEST-MAPID-ANDROID.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        parsed = ast.parse(module.RUNNER)
        func = [node for node in parsed.body if isinstance(node,ast.FunctionDef) and node.name=="repair"]
        self.assertEqual(len(func),1)
        base = Path("/synthetic")/"compile"
        data = b"test"
        owner = {"compiler":record(data)}
        receipt = SimpleNamespace(ARCHIVE="Data/Scripts.rxdata",MAX_RUBY=1234,record=record,
                                  validate_owner=Mock(),validate_compiler_archive=Mock())
        launcher = SimpleNamespace(plain=Mock(return_value=data),require=module.require,status=Mock())
        env = dict(receipt=receipt,launcher=launcher)
        exec(compile(ast.Module(body=func,type_ignores=[]),"<digest-verify-fixture>","exec"),env)
        from unittest.mock import patch
        stage_main = b"make_sha256.call.update( # BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1"
        with patch("qa.mapid_lab.android_integrated_script_bridge.entries",return_value=[(1,b"Main",stage_main)]):
            for status in ("open_joiplay","transfer","compile_error"):
                launcher.status.return_value=(status,base)
                with self.assertRaisesRegex(ValueError,"conclua a compilação"):
                    env["repair"](base,base,base,base,{},owner)
            launcher.status.return_value=("compile_output_unverified",base)
            self.assertIs(env["repair"](base,base,base,base,{},owner),owner)
        self.assertNotIn("retry.migrate(",module.RUNNER)
