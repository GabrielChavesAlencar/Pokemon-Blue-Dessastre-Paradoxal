"""Synthetic filesystem regression tests: no real game, user data or media."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.mapid_windows import deployment as d


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mapid-deploy-test-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = d.own(self.base / "BlueMapIDLabDeployment")

    def runtime(self, rev="1" * 40):
        folder = self.root / "incoming" / rev
        payload = folder / "runtime"
        (payload / "Data").mkdir(parents=True)
        for name in ("Game.exe", "Data/MapInfos.rxdata", "Data/Tilesets.rxdata",
                     "Data/Scripts.rxdata", "Data/Map101.rxdata", "Data/Autotiles.rxdata"):
            (payload / name).write_bytes(("fixture:" + name).encode())
        return folder

    def pin(self, folder, rev):
        raw = d.wire(d.manifest_for(folder, rev))
        (folder / "manifest.json").write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def test_save_formats_and_backups_rejected(self):
        rev = "1" * 40
        folder = self.runtime(rev)
        for name in ("profile.sav", "backup.SAV.BAK", "personal.rvdata2",
                     "profile.rvdata.old", "player.sav.bak.1", "save.rxdata",
                     "user.rxdata", "Data/Save01.rxdata", "Data/File_3.rxdata",
                     "Data/Auto2.rxdata.bak", "Data/Game.rxdata", "Data/profile.sav"):
            with self.subTest(name=name):
                p = folder / "runtime" / name
                p.write_bytes(b"synthetic")
                try:
                    with self.assertRaisesRegex(ValueError, "save or special file"):
                        self.pin(folder, rev)
                finally:
                    p.unlink()

    def test_save_directories_and_ui_art(self):
        rev = "1" * 40
        folder = self.runtime(rev)
        art = folder / "runtime/Graphics/UI/Save"
        art.mkdir(parents=True)
        (art / "button.png").write_bytes(b"fixture art")
        self.pin(folder, rev)
        (art / "profile.sav").write_bytes(b"synthetic")
        with self.assertRaises(ValueError):
            self.pin(folder, rev)
        (art / "profile.sav").unlink()
        save_dir = folder / "runtime/Saves"
        save_dir.mkdir()
        with self.assertRaises(ValueError):
            self.pin(folder, rev)

    def test_compiled_scripts_are_required(self):
        rev = "1" * 40
        folder = self.runtime(rev)
        (folder / "runtime/Data/Scripts.rxdata").unlink()
        with self.assertRaisesRegex(ValueError, "essential runtime files missing"):
            self.pin(folder, rev)

    def test_install_update_rollback_and_repeat(self):
        a, b = "1" * 40, "2" * 40
        a_pin = self.pin(self.runtime(a), a)
        b_pin = self.pin(self.runtime(b), b)
        self.assertEqual(d.publish(self.root, a, a_pin), "installed")
        self.assertEqual(d.publish(self.root, a, a_pin), "unchanged")
        self.assertEqual(d.publish(self.root, b, b_pin), "updated")
        self.assertEqual(d.rollback(self.root), a)
        self.assertEqual(d.read_state(self.root)["current"]["revision"], a)
        self.assertEqual(d.rollback(self.root), b)

    def test_tampered_input_never_switches_current(self):
        a, b = "1" * 40, "2" * 40
        a_pin = self.pin(self.runtime(a), a)
        self.assertEqual(d.publish(self.root, a, a_pin), "installed")
        folder = self.runtime(b)
        b_pin = self.pin(folder, b)
        (folder / "runtime/profile.sav").write_bytes(b"synthetic")
        with self.assertRaises(ValueError):
            d.publish(self.root, b, b_pin)
        self.assertEqual(d.read_state(self.root)["current"]["revision"], a)
        self.assertFalse((self.root / "versions" / b).exists())

    def test_wrong_pin_never_publishes(self):
        rev = "1" * 40
        self.pin(self.runtime(rev), rev)
        with self.assertRaisesRegex(ValueError, "manifest pin differs"):
            d.publish(self.root, rev, "0" * 64)
        self.assertIsNone(d.read_state(self.root))

    def test_interruption_before_switch_preserves_current(self):
        a, b = "1" * 40, "2" * 40
        d.publish(self.root, a, self.pin(self.runtime(a), a))
        b_pin = self.pin(self.runtime(b), b)
        def interrupt(point):
            if point == "before_pointer":
                raise RuntimeError("fixture interruption")
        with self.assertRaisesRegex(RuntimeError, "fixture interruption"):
            d.publish(self.root, b, b_pin, interrupt)
        self.assertEqual(d.read_state(self.root)["current"]["revision"], a)
        self.assertEqual(d.publish(self.root, b, b_pin), "updated")

    def test_corrupt_previous_version_cannot_be_restored(self):
        a, b = "1" * 40, "2" * 40
        d.publish(self.root, a, self.pin(self.runtime(a), a))
        d.publish(self.root, b, self.pin(self.runtime(b), b))
        (self.root / "versions" / a / "runtime/Game.exe").write_bytes(b"corrupted fixture")
        with self.assertRaises(ValueError):
            d.rollback(self.root)
        self.assertEqual(d.read_state(self.root)["current"]["revision"], b)

    def test_unowned_directory_rejected(self):
        other = self.base / "other"
        other.mkdir()
        root = other / "BlueMapIDLabDeployment"
        root.mkdir()
        with self.assertRaises(ValueError):
            d.own(root)


if __name__ == "__main__":
    unittest.main()
