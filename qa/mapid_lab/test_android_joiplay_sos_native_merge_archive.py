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
