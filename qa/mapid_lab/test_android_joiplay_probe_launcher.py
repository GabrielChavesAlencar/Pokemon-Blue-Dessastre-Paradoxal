import os
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch
from qa.mapid_lab import android_joiplay_probe_launcher as p


class ProbeLauncher(TestCase):
    def test_no_active_session_does_not_make_a_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp).resolve()
            download=home/"Download"
            download.mkdir()
            work=home/".cache/BlueMapID-Android-Integrado-build"/p.l.PREPARED_REPAIR_REVISION
            work.mkdir(parents=True,mode=0o700)
            with patch.object(p,"write_probe") as writer, patch.object(p,"probe_payload") as payload:
                with self.assertRaises(FileNotFoundError):
                    p.existing_probe(home,download)
                self.assertEqual(list(work.iterdir()),[])
                lock=work/"workshop.lock"
                os.close(os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600))
                with self.assertRaises(FileNotFoundError):
                    p.existing_probe(home,download)
                self.assertEqual(list(work.iterdir()),[lock])
                self.assertEqual(list(download.iterdir()),[])
                writer.assert_not_called()
                payload.assert_not_called()
