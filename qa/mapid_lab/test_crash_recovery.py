import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from crash_recovery import PHASES, create_case, exercise
from migration import NATIVE_SLOT, VERSION, digest
from registry import RegistryError
from run_native_crash_recovery import W06B_MARKER, verified_inputs


class AbruptRecovery(unittest.TestCase):
    def test_owned_child_phases_and_fail_closed_controls(self):
        with TemporaryDirectory(prefix="blue-mapid-w06c-") as name:
            out = exercise(Path(name), b"synthetic old\x00", b"synthetic new\x00")
            self.assertEqual([r["phase"] for r in out["phases"]], list(PHASES))
            self.assertEqual([r["result"] for r in out["phases"]],
                             ["already_original_before_journal", "already_original", "restored"])
            self.assertEqual(out["controls"],
                             dict.fromkeys(("live_child", "wrong_token", "wrong_phase",
                                            "unknown_slot", "unknown_backup"), "preserved"))

    def test_alien_lock_never_removed(self):
        with TemporaryDirectory(prefix="blue-mapid-w06c-") as name:
            with create_case(Path(name), "before_publish", b"synthetic old", b"synthetic new") as tx:
                tx.lock.mkdir()
                f = tx.lock/"unrelated.txt"
                f.write_bytes(b"unowned")
                with self.assertRaises(RegistryError):
                    tx.recover()
                with self.assertRaises(RegistryError):
                    tx.start()
                self.assertEqual(f.read_bytes(), b"unowned")
                self.assertEqual(tx.slot.read_bytes(), b"synthetic old")


    def test_verified_windows_ingress_rejects_changed_candidate_or_backup(self):
        with TemporaryDirectory(prefix="blue-mapid-w06c-") as name:
            root = Path(name).resolve()
            profile = root/"blue-mapid-w06-profile"
            saves, candidate = profile/"mapid-w06-model-native-saves", profile/"candidate"
            saves.mkdir(parents=True)
            candidate.mkdir()
            old = b"\x04\x08" + 150*b"synthetic legacy "
            new = b"\x04\x08" + 150*b"synthetic migrated "
            (saves/".mapid-lab-synthetic").write_bytes(VERSION.encode("ascii"))
            (saves/NATIVE_SLOT).write_bytes(old)
            (saves/"synthetic.backup").write_bytes(old)
            (candidate/NATIVE_SLOT).write_bytes(new)
            receipt = root/"mapid-w06b.json"
            receipt.write_text(json.dumps({
                "marker": W06B_MARKER, "maps": [999, 1000, 1000, 999], "pids": [111, 222, 333, 444],
                "destination_disk_only_event": 44, "original_sha256": digest(old),
                "restored_sha256": digest(old), "migrated_sha256": digest(new),
            }), encoding="utf-8")
            self.assertEqual(verified_inputs(profile, receipt), (old, new))
            for bad in (candidate/NATIVE_SLOT, saves/"synthetic.backup"):
                current = bad.read_bytes()
                bad.write_bytes(current + b"changed")
                with self.assertRaisesRegex(RegistryError, "native save bytes"):
                    verified_inputs(profile, receipt)
                self.assertEqual(bad.read_bytes(), current + b"changed")
                bad.write_bytes(current)


if __name__ == "__main__":
    unittest.main()
