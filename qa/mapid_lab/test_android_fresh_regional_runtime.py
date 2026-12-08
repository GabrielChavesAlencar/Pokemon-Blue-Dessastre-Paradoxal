"""Fresh ABI and custody fixtures, without starting JoiPlay or reusing a lease."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from qa.mapid_lab import android_fresh_regional_runtime as fresh
from qa.mapid_lab import android_integrated_termux_launcher as launch
from qa.mapid_lab import android_joiplay_sos_native_merge as producer
from qa.mapid_lab.android_integrated_compile_receipt import record


class FreshRuntime(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.snapshot = self.root / "native-pbs"
        self.snapshot.mkdir(mode=0o700)
        (self.snapshot / "PBS").mkdir(mode=0o700)
        self.before = {}
        self.native = {}
        for rel in fresh.OBSERVED:
            self.before[rel] = ("fixture original: " + rel).encode()
            self.native[rel] = ("fixture actual native result: " + rel).encode()
        ref = b"[SLOWPOKE]\nConditionalSOS = SHELLDER,Water,,SLOWBRO,Land,\n"
        rel = "PBS/pokemon.txt"
        self.before[rel] = ref
        self.native[rel] = b"[SLOWPOKE]\nConditionalSOS = SHELLDER,Water,SLOWBRO,Land\nNewFlag = actual-native\n"
        self.before.update({p: ref for p in fresh.REFERENCES.values()})
        self.hashes = {rel: (record(self.before[rel])["sha256"], record(raw)["sha256"])
                       for rel, raw in self.native.items()}
        for rel, raw in self.native.items():
            path = self.snapshot / rel
            path.write_bytes(raw)
            path.chmod(0o600)

    def test_actual_merge_planner_requires_matching_bytes_and_preserves_other_native_properties(self):
        with patch.object(fresh, "OBSERVED", self.hashes), patch.object(producer, "OBSERVED", self.hashes):
            new = fresh.read_native_merge_snapshot(self.snapshot, self.root)
            patched, repaired = fresh.derive_merged_pbs(self.before.__getitem__, new)
            self.assertEqual(repaired, 1)
            self.assertIn(b"SHELLDER,Water,,SLOWBRO,Land,", patched["PBS/pokemon.txt"])
            self.assertIn(b"NewFlag = actual-native", patched["PBS/pokemon.txt"])
            self.assertEqual(patched["PBS/moves.txt"], new["PBS/moves.txt"])
            wrong = {**self.before, "PBS/moves.txt": b"other recipe"}
            with self.assertRaisesRegex(ValueError, "outside the observed native merge"):
                fresh.derive_merged_pbs(wrong.__getitem__, new)

    def test_snapshot_refuses_missing_changed_extra_and_linked_paths(self):
        rel = "PBS/moves.txt"
        p = self.snapshot / rel
        with patch.object(fresh, "OBSERVED", self.hashes):
            self.assertEqual(fresh.read_native_merge_snapshot(self.snapshot,self.root), self.native)
            p.write_bytes(b"!" * len(self.native[rel]))
            with self.assertRaisesRegex(ValueError, "attested file digest differs"):
                fresh.read_native_merge_snapshot(self.snapshot,self.root)
            p.unlink()
            with self.assertRaisesRegex(ValueError, "six PBS outputs"):
                fresh.read_native_merge_snapshot(self.snapshot,self.root)
            direct = p.with_name("unknown_extra.txt")
            direct.write_bytes(self.native[rel])
            direct.chmod(0o600)
            p.symlink_to(direct)
            with self.assertRaisesRegex(ValueError, "six PBS outputs"):
                fresh.read_native_merge_snapshot(self.snapshot,self.root)
            elsewhere = self.root / "other-source"
            direct.rename(elsewhere)
            p.unlink()
            p.symlink_to(elsewhere)
            with self.assertRaisesRegex(ValueError, "private bounded file"):
                fresh.read_native_merge_snapshot(self.snapshot,self.root)

    def test_real_transfer_ledger_gate_precedes_any_archive_rewrite(self):
        ledger = fresh.LEDGER.read_bytes()
        entries = fresh.checked_ledger(ledger)
        self.assertEqual(len(entries), 164)
        files = {p:r["before"] for p,r in entries.items()}
        files.pop(next(iter(entries)))
        merged = dict(self.native)
        files.update({p:record(b) for p,b in merged.items()})
        with patch.object(fresh,"rebind_exact_archive") as compiler:
            with self.assertRaisesRegex(ValueError, "measured transfer preimage"):
                fresh.attach_fresh_compiler({"files":files},{},b"",merged,ledger)
            compiler.assert_not_called()

    def test_current_revision_selection_never_adopts_existing_legacy_namespace(self):
        new = "a" * 40
        self.assertEqual(launch.select_work_revision(new,False),new)
        self.assertEqual(launch.select_work_revision(new,True),launch.PREPARED_REPAIR_REVISION)
        with self.assertRaisesRegex(ValueError, "nova prova regional"):
            fresh.validate_fresh_compiler({"schema":1,"files":{}},{"schema":1},b"")


if __name__ == "__main__":
    unittest.main()
