import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[2]
FILE=ROOT/"downloads/android-mapid/VERIFICAR-COMPILACAO-MAPID-ANDROID.py"
SPEC=importlib.util.spec_from_file_location("sos_bundle",FILE)
BUNDLE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUNDLE)


class AddressedCandidateBundle(TestCase):
    def test_pinned_complete_overlay_and_resume_only(self):
        with tempfile.TemporaryDirectory() as t:
            overlay=Path(t).resolve()
            BUNDLE.materialize_patch(overlay)
            files=sorted((overlay/"qa/mapid_lab").glob("*.py"))
            self.assertEqual(len(files),32)
            for path in files:
                self.assertEqual(path.read_bytes(),(ROOT/"qa/mapid_lab"/path.name).read_bytes(),path.name)
            runner=BUNDLE.RUNNER
            anchor="launcher.main(rev, bootstrap_protocol=1"
            self.assertEqual(runner.count(anchor),1)
            runner=runner.replace(anchor,'''def noop(rev, *, bootstrap_protocol, project_cache, resume_prepared, recover_joiplay_json):
    assert bootstrap_protocol==1 and resume_prepared and recover_joiplay_json
    assert launcher.recover_existing_json is repair
    assert retry.__name__.endswith('rehydrate_session')
    assert launcher.export_manual_candidate is export.candidate
    assert package + 'android_integrated_hoenn_candidate' in sys.modules
    print("SOS-retry-only")
launcher.main=noop
'''+anchor)
            out=subprocess.run([sys.executable,"-I","-B","-c",runner,str(overlay),str(ROOT),BUNDLE.PINNED_REVISION],
                              capture_output=True,text=True,check=True,timeout=20)
            self.assertEqual(out.stdout.strip(),"SOS-retry-only")
