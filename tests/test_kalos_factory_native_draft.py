import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import factory_native_qa as f

class Draft(unittest.TestCase):
    def test_native_proofs_are_case_specific(self):
        self.assertIn("case=serena-win partner=Serena outcome=1",f.ready("serena-win"))
        self.assertIn("case=calem-defeat partner=Calem outcome=2",f.ready("calem-defeat"))
        with self.assertRaises(KeyError):
            f.ready("generic")

    def test_save_guard_and_exact_current_source(self):
        raw=Path("scripts/regions/KalosBallFactory.rb").read_bytes()
        self.assertEqual(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),f.CURRENT_FACTORY_BLOB)
        with TemporaryDirectory() as d:
            folder=Path(d)
            f.no_save_files([folder])
            (folder/"File A.rxdata").write_bytes(b"synthetic sentinel")
            with self.assertRaisesRegex(ValueError,"wrote a save"):
                f.no_save_files([folder])

    def test_add_only_exact_cold_calem_variant(self):
        tt,tr="PBS/trainer_types_kalos_ball_factory.txt","PBS/trainers_kalos_ball_factory.txt"
        full={tt:b"[BLUE_KALOS_FACTORY_ALLY_M]\nGender = Male\n",
              tr:b"[BLUE_KALOS_FACTORY_ALLY_M,Calem,0]\nPokemon = MEOWSTIC,37\nPokemon = ABSOL,37\nPokemon = DELPHOX,39\n[BLUE_KALOS_FACTORY_ALLY_M,Calem,1]\nWRONG\n"}
        fixture=SimpleNamespace(factory=SimpleNamespace(PBS_NAMES=(tt,tr),fragments=lambda game:full))
        baseline={tt:b"[scientists and Serena]\n",tr:b"[scientists and Serena,0]\n"}
        out=f.add_calem(fixture,None,baseline)
        self.assertTrue(out[tr].startswith(baseline[tr]))
        self.assertNotIn(b"WRONG",out[tr])
        with self.assertRaises(ValueError):
            f.add_calem(fixture,None,out)

    def test_workflow_never_triggers_directly_and_serializes_windows(self):
        w=Path(".github/workflows/kalos-k09-factory-native-qa.yml").read_text()
        self.assertIn("  workflow_call:",w)
        self.assertIn("max-parallel: 1",w)
        self.assertNotIn("  push:",w)
        self.assertNotIn("upload-artifact",w)
        h=Path("qa/kalos_campaign/native_two_cases.rb").read_text()
        self.assertNotIn(".decision=",h.replace(".decision==",""))
        self.assertIn("SaveData.singleton_class.prepend(NoSave)",h)
        self.assertIn("result[0,2]==[2,2]",h)
        self.assertIn("File.open(dest,\"wbx\")",h)

if __name__=="__main__":
    unittest.main()
