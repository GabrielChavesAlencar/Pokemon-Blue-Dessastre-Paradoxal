from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from qa.kalos_r12_corridor import compare_991_aa as aa


def row(data):
    return {"size": len(data), "sha256": sha256(data).hexdigest()}


class Compare991AA(unittest.TestCase):
    def setUp(self):
        context = {"revision": aa.REVISION, "ingredients": dict(aa.INGREDIENTS),
                   "run": ["101", "1", "recipe_aa"], "profile": "disposable",
                   "restore_sha256": sha256(b"frozen-input-witness").hexdigest()}
        self.files = {aa.SCRIPTS: row(b"scripts"), "Data/A.dat": row(b"one"), "Data/Z.dat": row(b"old")}
        self.snapshots = {
            (arm, point): {"arm": arm, "checkpoint": point,
                           "context": deepcopy(context), "files": deepcopy(self.files)}
            for arm in aa.ARMS for point in aa.CHECKPOINTS
        }

    def test_order_independent(self):
        for point in aa.CHECKPOINTS:
            self.snapshots["A2", point]["files"] = dict(reversed(tuple(self.files.items())))
        result = aa.compare(self.snapshots)
        self.assertTrue(result["reproducible"])
        self.assertIsNone(result["first_difference"])
        self.assertFalse(any(result["differences"].values()))

    def test_missing_and_different_bytes_at_same_size(self):
        files = self.snapshots["A2", "scripts_restored"]["files"]
        del files["Data/A.dat"]
        files["Data/Z.dat"] = row(b"new")
        self.snapshots["A1", "sealed"]["files"]["Data/seal.dat"] = row(b"seal")
        result = aa.compare(self.snapshots)
        self.assertFalse(result["reproducible"])
        self.assertEqual(result["first_difference"], "scripts_restored")
        self.assertEqual(result["differences"]["scripts_restored"], {
            "Data/A.dat": {"a1": row(b"one"), "a2": None},
            "Data/Z.dat": {"a1": row(b"old"), "a2": row(b"new")},
        })
        self.assertEqual(result["differences"]["sealed"], {
            "Data/seal.dat": {"a1": row(b"seal"), "a2": None},
        })

    def test_context_must_match_and_use_the_pins(self):
        for field, bad in (("revision", "0" * 40), ("ingredients", {}), ("profile", "personal"),
                           ("run", ["102", "1", "recipe_aa"]), ("restore_sha256", "0" * 64)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                trial = deepcopy(self.snapshots)
                trial["A2", "sealed"]["context"][field] = bad
                aa.compare(trial)
        for snapshot in self.snapshots.values():
            snapshot["context"]["ingredients"]["johto_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "ingredient pins"):
            aa.compare(self.snapshots)

    def test_private_paths_are_refused(self):
        for name in ("Saves/File A.rxdata", "Data/Game.rxdata", "Data/../outside", "C:/Users/demo",
                     "AppData/Roaming/arbitrary", "Data/slot.sav.bak"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                trial = deepcopy(self.snapshots)
                trial["A1", "sealed"]["files"][name] = row(b"example")
                aa.compare(trial)

    def test_disposable_profile_is_not_enumerated(self):
        with TemporaryDirectory() as directory:
            profile = Path(directory).resolve()
            for child in ("roaming", "local", "home"):
                (profile / child).mkdir()
            nested = profile / "roaming/AppData"
            nested.mkdir()
            with patch.object(Path, "rglob", side_effect=AssertionError("walked isolated profile")):
                aa.check_disposable_profile(profile)
            with self.assertRaisesRegex(ValueError, "layout differs"):
                (profile / "home").rmdir()
                aa.check_disposable_profile(profile)

    def test_missing_checkpoint_is_refused(self):
        del self.snapshots["A2", "sealed"]
        with self.assertRaisesRegex(ValueError, "all three checkpoints"):
            aa.compare(self.snapshots)

    def test_repeated_bad_scripts_restoration_is_not_reproducible(self):
        for arm in aa.ARMS:
            self.snapshots[arm, "scripts_restored"]["files"][aa.SCRIPTS] = row(b"changed")
        result = aa.compare(self.snapshots)
        self.assertFalse(result["reproducible"])
        self.assertEqual(result["scripts_restored"], {"A1": False, "A2": False})
        self.assertIsNone(result["first_difference"])


if __name__ == "__main__":
    unittest.main()
