"""JoiPlay user data is excluded without traversal or copying."""
from pathlib import Path
import tempfile
from unittest import TestCase

from qa.mapid_lab.android_integrated_postcompile_plan import safe_plan_path
from qa.mapid_lab.test_android_integrated_postcompile_v2 import OwnedCompilerV2


class UserDataExclusion(TestCase):
    def test_user_data_is_not_a_candidate_input(self):
        owned=OwnedCompilerV2()
        self.addCleanup(owned.doCleanups)
        owned.setUp()
        with tempfile.TemporaryDirectory() as tmp:
            unrelated=Path(tmp)
            protected=unrelated/"current-save"
            protected.write_bytes(b"outside")
            (owned.f.base.root/"UserData").symlink_to(unrelated,target_is_directory=True)
            plan=owned.f.plan()
            self.assertFalse(any("userdata" in k.casefold() for k in plan["files"]))
            self.assertEqual(protected.read_bytes(),b"outside")
            with self.assertRaises(ValueError):
                safe_plan_path("UserData/a.dat")
