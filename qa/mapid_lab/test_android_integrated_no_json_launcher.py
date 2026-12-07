"""Recovery entrypoint isolation and post-migration owner refresh."""
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

from qa.mapid_lab import android_integrated_no_json_session as recovery
from qa.mapid_lab import android_integrated_termux_launcher as launch


class Launcher(TestCase):
    def test_requires_prior_workshop_mode_without_reading_device(self):
        with patch.object(launch.Path,"home",side_effect=AssertionError("read device")):
            with self.assertRaisesRegex(ValueError,"só funciona na oficina existente"):
                launch.main("a"*40,recover_joiplay_json=True)

    def test_refreshes_exact_owner_and_never_rebuilds_or_recopies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            stage=root/"stage"
            (stage/"Data").mkdir(parents=True)
            download=root/"Download"
            journal=root/"handoff-private"
            journal.mkdir(mode=0o700)
            (root/"original-archive.rxdata").write_bytes(b"original")
            (root/"ordinary-archive.rxdata").write_bytes(b"ordinary")
            old=dict(nonce="a"*32,scope_digest="b"*64,compiler="old")
            new=dict(old,compiler="new")
            owner_file=stage/launch.OWNER
            owner_file.write_bytes(launch.canonical_json(old))

            def fake_migrate(old_stage,dest,state,*,source,owner,original,ordinary):
                self.assertEqual((old_stage,dest,state),(stage,download,journal))
                self.assertEqual((source,owner,original,ordinary),({},old,b"original",b"ordinary"))
                owner_file.write_bytes(launch.canonical_json(new))
                return True

            with patch.object(recovery,"migrate",side_effect=fake_migrate), \
                 patch.object(launch,"validate_owner"), \
                 patch.object(launch,"prepare_new",side_effect=AssertionError("attempt to rebuild")):
                self.assertEqual(launch.recover_existing_json(stage,download,root,root,{},old),new)
            self.assertFalse(download.exists())
