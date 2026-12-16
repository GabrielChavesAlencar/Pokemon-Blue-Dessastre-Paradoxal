"""End-to-end offline installer tests using generated placeholder files only."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

from scripts.mapid_windows import deployment as d
from scripts.mapid_windows import installer as i


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="mapid-installer-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "BlueMapIDLabDeployment"
        self.a = "a" * 40
        self.b = "b" * 40

    def fixture(self, rev):
        prepared = self.base / rev
        runtime = prepared / "runtime"
        (runtime / "Data").mkdir(parents=True)
        for name in ("Game.exe", "Data/MapInfos.rxdata", "Data/Tilesets.rxdata",
                     "Data/Scripts.rxdata", "Data/Map001.rxdata"):
            (runtime / name).write_bytes((rev + ":" + name).encode())
        raw = d.wire(d.manifest_for(prepared, rev))
        (prepared / "manifest.json").write_bytes(raw)
        return prepared, hashlib.sha256(raw).hexdigest()

    def package(self, rev):
        folder, pin = self.fixture(rev)
        archive = self.base / (rev + ".zip")
        report = i.pack(folder, archive, rev, pin)
        self.assertEqual(report["archive_sha256"], d.digest(archive))
        self.assertEqual(report["bytes"], archive.stat().st_size)
        return archive, pin

    def test_pack_install_update_rollback(self):
        old, ap = self.package(self.a)
        new, bp = self.package(self.b)
        self.assertEqual(i.current(self.root), {"current": None, "previous": None})
        self.assertFalse(self.root.exists())
        self.assertEqual(i.install_archive(self.root, old, self.a, ap), "installed")
        self.assertEqual(i.install_archive(self.root, old, self.a, ap), "unchanged")
        self.assertEqual(i.install_archive(self.root, new, self.b, bp), "updated")
        self.assertEqual(i.current(self.root, True)["current"]["revision"], self.b)
        self.assertEqual(d.rollback(self.root), self.a)
        self.assertEqual(i.current(self.root, True)["current"]["revision"], self.a)
        self.assertEqual(list((self.root / "incoming").iterdir()), [])

    def modified(self, archive, replace=None, extras=()):
        path = self.base / "modified.zip"
        with zipfile.ZipFile(archive) as source, zipfile.ZipFile(path, "w") as out:
            for info in source.infolist():
                content = source.read(info)
                if replace and info.filename == replace[0]:
                    content = replace[1]
                out.writestr(info, content)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                for name, content in extras:
                    out.writestr(name, content)
        return path

    def assert_rejected(self, path, revision, pin):
        with self.assertRaises((ValueError, zipfile.BadZipFile, OSError)):
            i.install_archive(self.root, path, revision, pin)
        self.assertEqual(i.current(self.root, True)["current"]["revision"], self.a)
        self.assertEqual(list((self.root / "incoming").iterdir()), [])
        self.assertFalse((self.root / "versions" / self.b).exists())

    def test_tampering_preserves_active_version(self):
        old, ap = self.package(self.a)
        new, bp = self.package(self.b)
        i.install_archive(self.root, old, self.a, ap)
        with zipfile.ZipFile(new) as archive:
            data = archive.read("runtime/Game.exe")
        path = self.modified(new, ("runtime/Game.exe", b"x" * len(data)))
        self.assert_rejected(path, self.b, bp)
        self.assert_rejected(new, self.b, "0" * 64)
        self.assert_rejected(new, self.b, ap)
        path.write_bytes(b"not zip")
        self.assert_rejected(path, self.b, bp)

    def test_path_traversal_alias_duplicates_and_save_refused(self):
        old, ap = self.package(self.a)
        new, bp = self.package(self.b)
        i.install_archive(self.root, old, self.a, ap)
        for name in ("../outside.txt", "/outside.txt", "C:/outside.txt",
                     "runtime/../outside.txt", "runtime/Data/Map001.rxdata:stream",
                     "runtime/Data/CON.txt", "runtime/Data/Map001.rxdata.",
                     "runtime/data/map001.rxdata", "runtime/Data/Map001.rxdata",
                     "runtime/profile.sav", "runtime\\outside.txt", "runtime/dir/"):
            with self.subTest(name=name):
                self.assert_rejected(self.modified(new, extras=[(name, b"x")]), self.b, bp)
        self.assertFalse((self.base / "outside.txt").exists())

    def test_symlink_member_refused(self):
        old, ap = self.package(self.a)
        new, bp = self.package(self.b)
        i.install_archive(self.root, old, self.a, ap)
        path = self.base / "symlink.zip"
        with zipfile.ZipFile(new) as source, zipfile.ZipFile(path, "w") as out:
            for info in source.infolist():
                content = source.read(info)
                if info.filename == "runtime/Game.exe":
                    info.create_system = 3
                    info.external_attr = (stat.S_IFLNK | 0o777) << 16
                out.writestr(info, content)
        self.assert_rejected(path, self.b, bp)

    def test_folder_collision_in_pinned_archive_refused(self):
        old, ap = self.package(self.a)
        i.install_archive(self.root, old, self.a, ap)
        prepared, _ = self.fixture(self.b)
        manifest = d.manifest_for(prepared, self.b)
        for names in [("Data/a", "data/b"), ("Data/a", "Data/a/b")]:
            with self.subTest(names=names):
                obj = dict(manifest)
                data = {**manifest["files"]}
                for name in names:
                    data[name] = {"sha256": hashlib.sha256(b"x").hexdigest(), "size": 1}
                obj["files"] = data
                raw = d.wire(obj)
                path = self.base / "collision.zip"
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("manifest.json", raw)
                    for name in manifest["files"]:
                        archive.write(prepared / "runtime" / name, "runtime/" + name)
                    for name in names:
                        archive.writestr("runtime/" + name, b"x")
                self.assert_rejected(path, self.b, hashlib.sha256(raw).hexdigest())

    def test_lock_prevents_second_install(self):
        archive, pin = self.package(self.a)
        d.own(self.root)
        with d.lock(self.root):
            with self.assertRaisesRegex(ValueError, "another installer"):
                i.install_archive(self.root, archive, self.a, pin)
        self.assertIsNone(d.read_state(self.root))

    def test_package_output_is_not_overwritten(self):
        prepared, pin = self.fixture(self.a)
        archive = self.base / "output.zip"
        archive.write_bytes(b"keep this")
        with self.assertRaises(FileExistsError):
            i.pack(prepared, archive, self.a, pin)
        self.assertEqual(archive.read_bytes(), b"keep this")
        with self.assertRaisesRegex(ValueError, "outside"):
            i.pack(prepared, prepared / "output.zip", self.a, pin)

    def test_cli_clean_install_and_verified_status(self):
        archive, pin = self.package(self.a)
        updated, updated_pin = self.package(self.b)
        executable = os.getenv("MAPID_INSTALLER_EXE")
        command = [executable] if executable else [sys.executable, "-m", "scripts.mapid_windows.installer"]
        def call(*args):
            return subprocess.run([*command, "--root", str(self.root), *args],
                                  capture_output=True, text=True, timeout=90)
        self.assertNotEqual(call("verify-current").returncode, 0)
        result = call("install", "--revision", self.a, "--manifest-sha256", pin,
                      "--archive", str(archive))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"result": "installed"})
        result = call("verify-current")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["current"]["revision"], self.a)
        result = call("install", "--revision", self.b, "--manifest-sha256", updated_pin,
                      "--archive", str(updated))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"result": "updated"})
        result = call("rollback")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"restored_revision": self.a})
        self.assertEqual(json.loads(call("status").stdout)["current"]["revision"], self.a)
        # Active content corruption must never be reported as verified.
        (self.root / "versions" / self.a / "runtime/Game.exe").write_bytes(b"x")
        self.assertNotEqual(call("verify-current").returncode, 0)


if __name__ == "__main__":
    unittest.main()
