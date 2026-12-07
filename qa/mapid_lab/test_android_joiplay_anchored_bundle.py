"""Check the standalone, offline command and exact overlay dispatch."""
import importlib.util
from hashlib import sha1
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[2]
SPEC=importlib.util.spec_from_file_location("anchored_bundle",ROOT/"downloads/android-mapid/CORRIGIR-PASTA-MAPID-ANDROID.py")
BUNDLE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUNDLE)


class AnchoredBundle(TestCase):
    def test_exact_nine_sources_and_resume_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            overlay=Path(tmp).resolve()
            BUNDLE.materialize_patch(overlay)
            files=sorted((overlay/"qa/mapid_lab").glob("*.py"))
            self.assertEqual(len(files),9)
            for path in files:
                blob=path.read_bytes()
                if path.name=="android_integrated_compile_receipt.py":
                    self.assertEqual(sha1(f"blob {len(blob)}\0".encode("ascii")+blob).hexdigest(),
                                     "dbca897f48a7c7a0aef1a93278615b9bfbd298ba")
                else:
                    self.assertEqual(blob,(ROOT/"qa/mapid_lab"/path.name).read_bytes(),path.name)
            runner=BUNDLE.RUNNER
            dispatch="launcher.main(rev,bootstrap_protocol=1"
            self.assertEqual(runner.count(dispatch),1)
            runner=runner.replace(dispatch,'''def noop(rev, *, bootstrap_protocol, project_cache, resume_prepared, recover_joiplay_json):
    assert bootstrap_protocol == 1 and resume_prepared and recover_joiplay_json
    assert launcher.recover_existing_json is recover
    assert repair.__file__.startswith(str(patch_root))
    print("anchored-resume-only")
launcher.main=noop
'''+dispatch)
            proc=subprocess.run([sys.executable,"-I","-B","-c",runner,str(overlay),str(ROOT),BUNDLE.PINNED_REVISION],
                                check=True,capture_output=True,text=True,timeout=20)
            self.assertEqual(proc.stdout.strip(),"anchored-resume-only")

    def test_missing_cache_cannot_trigger_fresh_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            with self.assertRaises(FileNotFoundError):
                BUNDLE.retained_checkout(root,None)
            self.assertEqual(list(root.iterdir()),[])
