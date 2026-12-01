from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from run_windows_matrix import ORDER, PLANS, ScopedOverlay, map_filename, summarize, validate_native


def sample(mode, nth, increment=0):
    # This is intentionally a parser fixture; no measurement claim derives from it.
    a, b, c = PLANS[mode]
    before = [a, 11, 6]

    def checkpoint(pos, switched):
        return {"position": pos, "healing": before, "last_switch": switched}

    trace = [checkpoint(pos, index >= 3) for index, pos in enumerate((
        before, [b, 3, 6], [c, 3, 6], [c, 5, 6], [b, 11, 6], before, [c, 5, 6]
    ))]
    value = 100*nth + increment
    route = {"trace": trace, "transfers_ns": [value]*4, "warm_map_load_ns": [value]*9,
             "checkpoint_reload_ns": value, "synthetic_save_bytes": 400}
    boot = {"checkpoint": trace[0], "ruby_main_to_render_ns": value*2, "setup_ns": value}
    memory = {"private_bytes": value, "working_set_bytes": value, "peak_working_set_bytes": value}
    return {"mode": mode, "pair": nth, "memory": {"boot": memory, "route": memory},
            "measurements": {"boot": boot, "route": route, "host_spawn_to_render_witness_ns": value*3}}


class WindowsDiagnostic(unittest.TestCase):
    def test_validates_complete_checkpoint_route(self):
        for mode in PLANS:
            m = sample(mode, 1)["measurements"]
            validate_native(mode, m["boot"], m["route"])
            wrong = deepcopy(m["route"])
            wrong["trace"][3]["last_switch"] = False
            with self.assertRaisesRegex(ValueError, "checkpoints"):
                validate_native(mode, m["boot"], wrong)
            invalid = deepcopy(m["route"])
            invalid["warm_map_load_ns"][0] = 0
            with self.assertRaisesRegex(ValueError, "unmeasured warm"):
                validate_native(mode, m["boot"], invalid)

    def test_median_of_three_and_paired_comparison(self):
        reports = [sample(mode, i, 50 if mode == "extended" else 0)
                   for i,pair in enumerate(ORDER, 1) for mode in pair]
        s = summarize(reports)
        self.assertEqual(s["median_of_three"]["baseline"]["native_transfer_median_ns"], 200)
        self.assertEqual(s["extended_vs_baseline_pct"]["native_transfer_median_ns"], 25)
        self.assertEqual(s["paired_extended_vs_baseline_pct"]["1"]["native_transfer_median_ns"], 50)
        with self.assertRaisesRegex(ValueError, "three"):
            summarize(reports[:-1])

    def test_mount_restore_and_unknown_file_protection(self):
        with TemporaryDirectory() as name:
            root = Path(name).resolve()
            data = root/"Data"
            overlay = root/"candidate"
            data.mkdir(); overlay.mkdir()
            stock = data/"MapInfos.rxdata"
            stock.write_bytes(b"donor stock")
            existing = data/"Map022.rxdata"
            existing.write_bytes(b"untouched game map")
            candidate = overlay/"MapInfos.rxdata"
            candidate.write_bytes(b"donor stock+three")
            for id_ in PLANS["extended"]:
                (overlay/map_filename(id_)).write_bytes(str(id_).encode())
            matrix = ScopedOverlay(data)
            matrix.mount(overlay, PLANS["extended"])
            self.assertEqual(stock.read_bytes(), candidate.read_bytes())
            self.assertEqual(existing.read_bytes(), b"untouched game map")
            matrix.restore()
            self.assertEqual(stock.read_bytes(), b"donor stock")
            self.assertEqual(set(data.iterdir()), {stock, existing})
            matrix.mount(overlay, PLANS["extended"])
            changed = data/map_filename(999)
            changed.write_bytes(b"unknown bytes")
            with self.assertRaisesRegex(ValueError, "not deleting"):
                matrix.restore()
            self.assertEqual(changed.read_bytes(), b"unknown bytes")


if __name__ == "__main__":
    unittest.main()
