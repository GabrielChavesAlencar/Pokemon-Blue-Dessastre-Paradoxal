from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase

from qa.mapid_lab.android_integrated_compile_boundary import PREFIX, REQUEST
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
from qa.mapid_lab.android_joiplay_sos_archive_guard import render_guard
from qa.mapid_lab.android_joiplay_anchored_directory import ruby_identity


class ArchiveGuard(TestCase):
    def test_only_optional_merge_omits_sos_even_if_it_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            nonce="3"*32
            stage=root/(PREFIX+nonce)
            for name in (REQUEST,HANDOFF):
                (stage/name).parent.mkdir(parents=True,exist_ok=True)
                (stage/name).write_bytes(b"fixture")
            code=render_guard(nonce).replace(ruby_identity(nonce),ruby_identity(nonce,root))
            prog=b"""
module GameData
  class Species
    def self.schema(forms=false)
      { "ConditionalSOS"=>["*meU",forms], "CallRate"=>["u",false] }
    end
  end
end
module Compiler
  def self.modify_pbs_file_contents_before_compiling
    raise 'unrelated property hidden' unless GameData::Species.schema.key?("CallRate")
    raise 'SOS input exposed to rewrite' if GameData::Species.schema(true).key?("ConditionalSOS")
    raise 'simulated failure'
  end
end
"""
            prog+=code.encode()
            prog+=b"""
raise 'normal parser changed' unless GameData::Species.schema.key?("ConditionalSOS")
begin
  Compiler.modify_pbs_file_contents_before_compiling
rescue RuntimeError => e
  raise unless e.message=='simulated failure'
end
raise 'schema not restored' unless GameData::Species.schema(true).key?("ConditionalSOS")
"""
            (stage/"contract.rb").write_bytes(prog)
            subprocess.run(["ruby","contract.rb"],cwd=stage,check=True,timeout=10)
