import unittest
from android_m03_kernel_witness import witness

N, B = b"a1" * 12, b"b2" * 12
P = b"org.example.engine:mkxp"
R = b",".join((N, B, b"101", b"new")) + b"\n"
S = b"101 (engine with ) in name) S " + b"0 " * 18 + b"987 0 0\n"


class KernelWitnessTest(unittest.TestCase):
    def check(self, receipt=R, stat=S, cmdline=P + b"\0"):
        return witness(receipt, stat, cmdline, expected_run=N, expected_boot=B, expected_mode=b"new", process_name=P)

    def test_live_kernel_ticks(self):
        self.assertEqual(self.check(), {"pid": 101, "start_ticks": 987})

    def test_wrong_phase_nonce_pid_name_or_dead_process(self):
        for changes in ({"receipt": R.replace(b"new", b"continue")}, {"receipt": R.replace(N, b"ff"*12)},
                        {"stat": S.replace(b"101 ", b"102 ", 1)}, {"stat": S.replace(b") S ", b") Z ")},
                        {"cmdline": b"org.example.engine\0"}, {"stat": b"permission denied"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check(**changes)


if __name__ == "__main__":
    unittest.main()
