"""Test the exact command payload without Termux, real profiles or source downloads."""
from pathlib import Path
import importlib.util
import subprocess
import sys
import tempfile
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[2]
SPEC=importlib.util.spec_from_file_location("probe_bundle",ROOT/"downloads/android-mapid/DIAGNOSTICAR-MAPID-ANDROID-JOIPLAY.py")
BUNDLE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUNDLE)


class ProbeBundle(TestCase):
    def test_bundle_matches_all_ten_sources_and_only_dispatches_probe(self):
        with tempfile.TemporaryDirectory() as t:
            overlay=Path(t).resolve()
            BUNDLE.materialize_patch(overlay)
            paths=sorted((overlay/"qa/mapid_lab").glob("*.py"))
            self.assertEqual(len(paths),10)
            for f in paths:
                self.assertEqual(f.read_bytes(),(ROOT/"qa/mapid_lab"/f.name).read_bytes())
            runner=BUNDLE.RUNNER
            anchor="launcher.main(rev, project_cache=Path(project))"
            self.assertEqual(runner.count(anchor),1)
            self.assertNotIn("recover_joiplay_json=True",runner)
            runner=runner.replace(anchor, 'launcher.main=lambda rev, *, project_cache: print("probe-only")\n'+anchor)
            done=subprocess.run([sys.executable,"-I","-B","-c",runner,str(overlay),str(ROOT),BUNDLE.PINNED_REVISION],
                                check=True,capture_output=True,text=True,timeout=20)
            self.assertEqual(done.stdout.strip(),"probe-only")

    def test_absent_cache_refuses_without_invoking_git(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t).resolve()
            with self.assertRaises(FileNotFoundError):
                BUNDLE.retained_checkout(base,None)
            self.assertEqual(list(base.iterdir()),[])
