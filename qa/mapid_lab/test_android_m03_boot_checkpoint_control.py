"""Exercise the production M03 archive guard + checkpoint in Linux scratch only.

This is a synthetic Ruby file-I/O control, not an Android or RGSS archive test.
It never unpacks a game, installs an app, reads a real save, or starts Main.
"""
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import unittest

from android_m03_boot_checkpoint import KNOWN_PHASE, checkpoint
from android_m03_supervised_archive import guard_source


NONCE = "11" * 12
TOKEN = "22" * 12
MARKER = KNOWN_PHASE["archive"]
HELPER = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()


class ArchiveCheckpointTest(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(TemporaryDirectory(prefix="m03-checkpoint-control-"))
        self.root = Path(scratch).resolve() / f"BlueMapIDM03-{NONCE}"
        self.root.mkdir()
        for leaf in ("Plugins", "Data", "M03-Evidence", "M03-Synthetic-Saves"):
            (self.root / leaf).mkdir()
        self.evidence = self.root / "M03-Evidence"
        self.saves = self.root / "M03-Synthetic-Saves"
        self.receipt = self.evidence / "ui-preflight.txt"
        self.result = self.evidence / f"boot-check-{TOKEN}-{MARKER}.txt"
        (self.root / "m03-profile-owner").write_bytes(f"{NONCE}\n".encode("ascii"))
        self.preflight = f"MAPID_M03_REAL_PATH_OK\nnonce={NONCE}\nsave_writes=0\n".encode("ascii")
        self.receipt.write_bytes(self.preflight)

    def launch(self, *, cwd=None, joiplay_rewrite=False):
        root = self.root.as_posix()
        self.assertRegex(root, re.compile(r"\A/[A-Za-z0-9_./-]+\Z", re.ASCII))
        script = guard_source(HELPER, root, NONCE, "new", None) + checkpoint(root, TOKEN, MARKER)
        # Failsafe proves the production checkpoint exits instead of falling through.
        script += b'raise "M03_TEST_EXECUTION_FELL_THROUGH"\n'
        if joiplay_rewrite:
            script = script.replace(b"Dir.pwd", b'""')
        return subprocess.run(["ruby"], cwd=cwd or self.root, input=script, capture_output=True, timeout=10)

    def assert_guard_refuses(self, expected_files):
        run = self.launch()
        self.assertEqual(run.returncode, 42, run.stderr)
        self.assertEqual(run.stderr.strip(), b"MAPID_M03_SUPERVISED_BOOT_REFUSED")
        self.assertEqual(run.stdout, b"")
        self.assertEqual(sorted(p.name for p in self.evidence.iterdir()), expected_files)
        self.assertEqual(list(self.saves.iterdir()), [])

    def test_valid_fixture_writes_one_fresh_marker_and_exits(self):
        run = self.launch()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual((run.stdout, run.stderr), (b"", b""))
        self.assertEqual(self.result.read_bytes(), f"M03_BOOT_CHECK {TOKEN} {MARKER} no_gameplay\n".encode())
        self.assertEqual({p.name for p in self.evidence.iterdir()}, {self.result.name, self.receipt.name})
        self.assertEqual(self.receipt.read_bytes(), self.preflight)
        self.assertEqual(list(self.saves.iterdir()), [])

    def test_joiplay_text_rewrite_keeps_valid_cwd(self):
        run = self.launch(joiplay_rewrite=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(self.result.read_bytes(), f"M03_BOOT_CHECK {TOKEN} {MARKER} no_gameplay\n".encode())
        self.assertEqual(list(self.saves.iterdir()), [])

    def test_joiplay_text_rewrite_still_refuses_unrelated_cwd(self):
        run = self.launch(cwd=self.root.parent, joiplay_rewrite=True)
        self.assertEqual(run.returncode, 42, run.stderr)
        self.assertEqual(run.stderr.strip(), b"MAPID_M03_SUPERVISED_BOOT_REFUSED")
        self.assertFalse(self.result.exists())
        self.assertEqual(list(self.saves.iterdir()), [])

    def test_missing_preflight_cannot_look_like_checkpoint_success(self):
        self.receipt.unlink()
        self.assert_guard_refuses([])

    def test_wrong_preflight_nonce_cannot_look_like_checkpoint_success(self):
        self.receipt.write_bytes(self.preflight.replace(NONCE.encode(), TOKEN.encode()))
        self.assert_guard_refuses([self.receipt.name])

    def test_foreign_plugin_cannot_look_like_checkpoint_success(self):
        (self.root / "Plugins" / "unexpected.txt").write_bytes(b"fixture")
        self.assert_guard_refuses([self.receipt.name])

    def test_existing_marker_is_neither_accepted_nor_overwritten(self):
        # A byte-perfect old marker must not be interpreted as a fresh success.
        previous = f"M03_BOOT_CHECK {TOKEN} {MARKER} no_gameplay\n".encode()
        self.result.write_bytes(previous)
        before = self.result.stat()
        run = self.launch()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b"Errno::EEXIST", run.stderr)
        self.assertEqual(self.result.read_bytes(), previous)
        after = self.result.stat()
        self.assertEqual((after.st_ino, after.st_mtime_ns), (before.st_ino, before.st_mtime_ns))
        self.assertEqual(list(self.saves.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
