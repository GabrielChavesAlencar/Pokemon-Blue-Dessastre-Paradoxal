"""Run the isolated runtime fixture on normal CI; no native game or saves."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class VermilionTicket(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ruby"), "Ruby ausente")
    def test_clerk_and_all_city_approaches_recheck_the_actual_ticket(self):
        test = subprocess.run(
            ["ruby", "tests/kanto_vermilion_ticket_runtime.rb"],
            cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=30,
        )
        self.assertEqual(test.returncode, 0, test.stdout + test.stderr)
        self.assertIn("KANTO_VERMILION_TICKET_CONTRACT_OK", test.stdout)


if __name__ == "__main__":
    unittest.main()
