from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from verify_android_cold_continue import verify, verify_bound

RUN = "a"*24
BUILD = "b"*64
SAVE = "c"*64


def sample():
    template = dict(map=10000, position=[5, 6], self_switch=[10000, 3, "A"],
                    enabled=True, save_sha256=SAVE)
    return dict(run=RUN, build=BUILD, session="m03-disposable",
                first=dict(deepcopy(template), pid=141, start_ticks=1000, boot_token="d"*24,
                           stage="saved", source="native-save-menu"),
                second=dict(deepcopy(template), pid=242, start_ticks=2000, boot_token="e"*24,
                            stage="resumed", source="title-continue"),
                boundary=dict(old_pid=141, new_pid=242, no_runtime_between=True,
                              old_start_ticks=1000, new_start_ticks=2000,
                              saved_sha256=SAVE, before_continue_sha256=SAVE))


class ColdContinue(unittest.TestCase):
    def test_consistency_is_not_native_proof(self):
        self.assertFalse(verify(sample(), RUN, BUILD)["native_attested"])

    def test_refuse_incomplete_or_changed_witnesses(self):
        for part, field, bad in (
            ("second", "map", 999),
            ("second", "position", [6, 6]),
            ("second", "enabled", False),
            ("second", "self_switch", [999, 3, "A"]),
            ("second", "boot_token", "d"*24),
            ("second", "pid", 141),
            ("second", "start_ticks", 1000),
            ("second", "source", "same-process-save-load"),
            ("first", "source", "script-call"),
            ("boundary", "no_runtime_between", False),
            ("boundary", "before_continue_sha256", "0"*64),
            ("boundary", "new_pid", 999),
        ):
            with self.subTest(part=part, field=field):
                record = sample()
                record[part][field] = bad
                with self.assertRaises(ValueError):
                    verify(record, RUN, BUILD)

    def test_refuse_unbound_run_or_build(self):
        for run, build in (("0"*24, BUILD), (RUN, "0"*64)):
            with self.assertRaises(ValueError):
                verify(sample(), run, build)

    def test_refuse_claim_by_input(self):
        record = sample()
        record["native_attested"] = True
        with self.assertRaises(ValueError):
            verify(record, RUN, BUILD)


class BoundColdContinue(unittest.TestCase):
    def setUp(self):
        self.pair = {"new": dict(shared=BUILD, scripts="1"*64, boot="d"*24),
                     "continue": dict(shared=BUILD, scripts="2"*64, boot="e"*24)}
        self.record = sample()
        self.record["builds"] = {"before_swap": dict(shared=BUILD, scripts="1"*64),
                                 "after_swap": dict(shared=BUILD, scripts="2"*64)}

    def test_bound_receipt_still_does_not_attest_execution(self):
        self.assertFalse(verify_bound(self.record, RUN, self.pair)["native_attested"])

    def test_reject_wrong_boot_archives_and_shared_files(self):
        for zone, field, value in (
            ("after_swap", "scripts", "1"*64),
            ("after_swap", "shared", "3"*64),
            ("before_swap", "scripts", "2"*64),
            ("before_swap", "shared", "3"*64),
        ):
            with self.subTest(zone=zone, field=field):
                record = deepcopy(self.record)
                record["builds"][zone][field] = value
                with self.assertRaises(ValueError):
                    verify_bound(record, RUN, self.pair)

    def test_reject_relabelled_witness_and_changed_save(self):
        self.record["second"]["boot_token"] = "f"*24
        with self.assertRaises(ValueError):
            verify_bound(self.record, RUN, self.pair)
        self.record["second"]["boot_token"] = "e"*24
        self.record["second"]["save_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            verify_bound(self.record, RUN, self.pair)

    def test_cli_routes_bound_receipts_to_new_verifier(self):
        with TemporaryDirectory() as temp:
            path, manifest = Path(temp) / "receipt.json", Path(temp) / "manifest.json"
            path.write_text(json.dumps(self.record))
            manifest.write_text(json.dumps(self.pair))
            cli = [sys.executable, str(Path(__file__).with_name("verify_android_cold_continue.py")),
                   str(path), "--run", RUN, "--manifest-pair", str(manifest)]
            result = subprocess.run(cli, check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(result.stdout)["marker"], "MAPID_M03_BOUND_COLD_RECEIPT_CONSISTENT")
            self.record["builds"]["after_swap"]["scripts"] = "0"*64
            path.write_text(json.dumps(self.record))
            result = subprocess.run(cli, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("differ from pinned inputs", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_reject_unseparated_modes(self):
        self.pair["continue"]["scripts"] = self.pair["new"]["scripts"]
        with self.assertRaises(ValueError):
            verify_bound(self.record, RUN, self.pair)


if __name__ == "__main__":
    unittest.main()
