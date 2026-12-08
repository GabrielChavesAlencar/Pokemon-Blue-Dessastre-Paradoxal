"""Exercise exact regional inventory through the same Ruby method call order."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from qa.mapid_lab.android_integrated_compile_receipt import record
from qa.mapid_lab.android_native_regional_pbs import PATHS, render_regional_inputs


class RegionalNativeInputs(unittest.TestCase):
    def test_restored_data_mtime_does_not_skip_full_compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in PATHS:
                (root/name).parent.mkdir(exist_ok=True)
                (root/name).write_bytes((name+"\n").encode())
            bindings = {name:record((root/name).read_bytes()) for name in PATHS}
            pre, post = render_regional_inputs(bindings)
            stub = '''
module Kernel
  alias regional_fixture_require require
  def require(name)
    return false if name == "digest/sha2"
    regional_fixture_require(name)
  end
end
module Compiler
  extend self
  def get_all_pbs_files_to_compile
    {
      TownMap: ["town_map",nil],
      Connection: ["map_connections",["PBS/map_connections.txt"]],
      Encounter: ["encounters",["PBS/encounters.txt"]],
      TrainerType: ["trainer_types",nil],
      Trainer: ["trainers",["PBS/trainers_other.txt","PBS/trainers_kanto.txt"]],
      Metadata: ["metadata",nil],
      MapMetadata: ["map_metadata",["PBS/map_metadata.txt"]]
    }
  end
  def compile_pbs_files
    @actual = get_all_pbs_files_to_compile
  end
  def compile_all(must)
    compile_pbs_files if must
  end
  def main
    get_all_pbs_files_to_compile
    compile_all(false)
  end
  def assert_fixture
    raise "lost full graph" unless @actual[:Connection].last ==
        ["PBS/map_connections.txt","PBS/map_connections_kanto.txt"]
    raise "lost trainer paths" unless @actual[:Trainer].last ==
        ["PBS/trainers.txt","PBS/trainers_kanto.txt","PBS/trainers_other.txt"]
    raise "lost projected meta" unless @actual[:MapMetadata].last ==
        ["PBS/map_metadata.txt","PBS/map_metadata_kanto.txt"]
  end
end
'''
            run = stub + pre + "Compiler.main\n" + post + "Compiler.assert_fixture\n"
            result = subprocess.run(["ruby","-e",run],cwd=root,capture_output=True,timeout=20)
            self.assertEqual((result.returncode,result.stderr),(0,b""))
            changed = root/"PBS/map_metadata.txt"
            data = changed.read_bytes()
            changed.write_bytes(data.lower().replace(b"pbs",b"key"))
            bad = subprocess.run(["ruby","-e",run],cwd=root,capture_output=True,timeout=20)
            self.assertNotEqual(bad.returncode,0)
            self.assertIn(b"does not match owned content: PBS/map_metadata.txt",bad.stderr)

    def test_cannot_bind_partial_or_unknown_inventory(self):
        records = {name:record(b"") for name in PATHS}
        records.pop("PBS/trainers_kanto.txt")
        with self.assertRaisesRegex(ValueError,"exactly"):
            render_regional_inputs(records)
