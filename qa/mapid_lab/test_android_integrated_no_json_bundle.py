"""The one-file Termux recovery contains and loads the exact tested overlay."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
FILE=ROOT/"downloads/android-mapid/RECUPERAR-MAPID-ANDROID-JOIPLAY.py"
spec=importlib.util.spec_from_file_location("mapid_recovery_delivery",FILE)
bundle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)


class Bundle(unittest.TestCase):
    def test_six_exact_files_and_isolated_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            overlay=Path(tmp).resolve()
            bundle.materialize_patch(overlay)
            paths=sorted((overlay/"qa/mapid_lab").glob("*.py"))
            self.assertEqual(len(paths),6)
            for path in paths:
                self.assertEqual(path.read_bytes(),(ROOT/"qa/mapid_lab"/path.name).read_bytes())
            code=bundle.RUNNER.split("launcher.main(",1)[0]+"print(launcher.__file__)"
            result=subprocess.run([sys.executable,"-I","-B","-c",code,str(overlay),str(ROOT),
                                   bundle.PINNED_REVISION],capture_output=True,check=True,timeout=20,text=True)
            self.assertEqual(Path(result.stdout.strip()).parent,overlay/"qa/mapid_lab")

    def test_changed_bundle_rejected_before_files_are_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            overlay=Path(tmp)
            prepared=dict(bundle.PATCHES)
            path=next(iter(prepared))
            prepared[path]=("0"*40,prepared[path][1])
            with patch.object(bundle,"PATCHES",prepared), self.assertRaisesRegex(ValueError,"não corresponde"):
                bundle.materialize_patch(overlay)
            self.assertFalse((overlay/"qa").exists())

    def test_does_not_fetch_absent_old_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            class NeverGit:
                def __getattr__(self,name):
                    raise AssertionError("must not initialize, fetch or checkout")
            with self.assertRaises(FileNotFoundError):
                bundle.retained_checkout(Path(tmp),NeverGit())
            self.assertFalse((Path(tmp)/bundle.PINNED_REVISION).exists())
