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
            body = current_render(*args).removeprefix(emitter.PORTABLE_SHA256_RUBY)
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
