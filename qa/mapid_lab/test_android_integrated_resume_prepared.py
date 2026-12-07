"""Local synthetic checks of recovery entry select/never-rebuild rules."""
from pathlib import Path
import tempfile
import unittest

from qa.mapid_lab import android_integrated_termux_launcher as cli


class Recovery(unittest.TestCase):
    def test_selects_only_the_known_immutable_old_revision(self):
        now="e"*40
        self.assertEqual(cli.select_work_revision(now,False),now)
        self.assertEqual(cli.select_work_revision(now,True),cli.PREPARED_REPAIR_REVISION)
        with self.assertRaises(ValueError):
            cli.select_work_revision(now,"f"*40)

    def test_missing_active_checkpoint_fails_rather_than_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp).resolve()/"active.json"
            with self.assertRaisesRegex(ValueError,"Não encontrei a montagem pronta"):
                cli.required_active_workshop(f,resume_prepared=True)
            self.assertIsNone(cli.required_active_workshop(f,resume_prepared=False))
            self.assertFalse(f.exists())
            obj={"schema":1,"revision":cli.PREPARED_REPAIR_REVISION,"session":"session-"+"b"*32}
            f.write_bytes(cli.canonical_json(obj))
            self.assertEqual(cli.required_active_workshop(f,resume_prepared=True),obj)
