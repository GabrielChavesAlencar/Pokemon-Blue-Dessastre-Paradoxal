from copy import deepcopy
import unittest

from verify_android_cold_continue import verify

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


if __name__ == "__main__":
    unittest.main()
