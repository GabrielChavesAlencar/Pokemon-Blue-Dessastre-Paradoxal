"""Run only the pinned existing-workshop launcher from its complete overlay."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[2]
FILE=ROOT/"downloads/android-mapid/RESTAURAR-CONTROLES-MAPID-ANDROID.py"
SPEC=importlib.util.spec_from_file_location("preload_bundle",FILE)
BUNDLE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUNDLE)


class PinnedPreloadBundle(TestCase):
    def test_exact_sources_and_offline_resume_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            overlay=Path(tmp).resolve()
            BUNDLE.materialize_patch(overlay)
            files=sorted((overlay/"qa/mapid_lab").glob("*.py"))
            self.assertEqual(len(files),17)
            for path in files:
                self.assertEqual(path.read_bytes(),(ROOT/"qa/mapid_lab"/path.name).read_bytes(),path.name)
            runner=BUNDLE.RUNNER
            dispatch="launcher.main(rev, project_cache=Path(project))"
            self.assertEqual(runner.count(dispatch),1)
            runner=runner.replace(dispatch,'''def noop(rev, *, bootstrap_protocol, project_cache, resume_prepared, recover_joiplay_json):
    assert bootstrap_protocol == 1 and resume_prepared and recover_joiplay_json
    assert launcher.launcher.recover_existing_json is launcher.repair
    assert launcher.launcher.export_manual_candidate is launcher.candidate
    print("owned-preload-resume-only")
launcher.launcher.main=noop
'''+dispatch)
            proc=subprocess.run([sys.executable,"-I","-B","-c",runner,str(overlay),str(ROOT),BUNDLE.PINNED_REVISION],
                                check=True,capture_output=True,text=True,timeout=25)
            self.assertEqual(proc.stdout.strip(),"owned-preload-resume-only")
