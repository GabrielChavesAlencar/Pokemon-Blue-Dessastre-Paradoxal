import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from qa.kalos_r12_corridor import run_991_aa_arm as driver

FIXTURE_PARENT = Path(__file__).resolve().parent


class MatchNativeInputs(unittest.TestCase):
    def test_restores_timestamps_of_matching_files_and_directories(self):
        with TemporaryDirectory(dir=FIXTURE_PARENT) as temporary:
            runtime = Path(temporary)
            path = runtime / "Data" / "part.dat"
            path.parent.mkdir()
            path.write_bytes(b"equal")
            files = {"Data/part.dat": {"size": 5, "sha256": driver.digest(path)}}
            frozen = {"files": files, "mtimes": driver.inventory_times(runtime)}
            for target in (path, path.parent):
                os.utime(target, ns=(0, 1_000_000_000))
            driver.match_inputs(runtime, files, frozen)
            self.assertEqual(driver.inventory_times(runtime), frozen["mtimes"])
            self.assertEqual(path.read_bytes(), b"equal")

    def test_different_bytes_refuse_without_changing_file_metadata(self):
        with TemporaryDirectory(dir=FIXTURE_PARENT) as temporary:
            runtime = Path(temporary)
            path = runtime / "part.dat"
            path.write_bytes(b"actual")
            actual = {"part.dat": {"size": 6, "sha256": driver.digest(path)}}
            frozen = {"files": {"part.dat": {"size": 6, "sha256": "a" * 64}},
                      "mtimes": {"part.dat": 1_000_000_000}}
            before = path.stat().st_mtime_ns
            with self.assertRaisesRegex(ValueError, "input bytes differ"):
                driver.match_inputs(runtime, actual, frozen)
            self.assertEqual(path.stat().st_mtime_ns, before)

    def test_existing_deployment_refuses_without_opening_state(self):
        with TemporaryDirectory(dir=FIXTURE_PARENT) as temporary:
            root = Path(temporary)
            (root / "BlueMapIDLabDeployment").mkdir()
            with patch.dict(os.environ, LOCALAPPDATA=temporary, MAPID_AA_KNOWN_LOCAL=temporary):
                with self.assertRaisesRegex(ValueError, "existing installation"):
                    driver.refuse_installation(root)


if __name__ == "__main__":
    unittest.main()
