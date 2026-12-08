"""QA wrapper checks only; no device access, network, parent shell or game."""
import ast
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from qa.mapid_lab import prepare_android_schema2_qa as wrapper


class StandaloneSchema2QA(unittest.TestCase):
    def test_embedded_exact_bootstrap_runs_helpers_only(self):
        helper = wrapper.verified_bootstrap()
        self.assertNotEqual(helper["PINNED_REVISION"], wrapper.CORE_REVISION)
        self.assertEqual(helper["ORIGIN"], "https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git")
        self.assertEqual(helper["ENTRY"], wrapper.CORE_ENTRY)
        self.assertTrue(callable(helper["checkout_owned"]) and callable(helper["one_session"]))
        with self.assertRaises((ValueError, wrapper.zlib.error)):
            wrapper.verified_bootstrap(wrapper._BOOTSTRAP + "AAAA")

    def test_first_and_resume_invocations_select_same_pin_and_never_legacy(self):
        repo = Path("/fixture/exact/core/project")
        snapshot = Path("/fixture/private/cache/PBS-native")
        first = wrapper.command(repo, snapshot)
        later = wrapper.command(repo, None)
        self.assertEqual(first[6:8], [wrapper.CORE_ENTRY, wrapper.CORE_REVISION])
        self.assertEqual(first[-2:], ["--regional-merged-pbs", str(snapshot)])
        self.assertEqual(later[-2:], [wrapper.CORE_REVISION, str(repo)])
        self.assertNotIn("--regional-merged-pbs", later)
        self.assertNotIn("--resume-4259-workshop", first + later)
        self.assertNotIn("--recover-joiplay-json", first + later)
        child = ast.parse(later[6])
        self.assertTrue(any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "verified"
                            for n in ast.walk(child)))

    def test_only_canonical_private_six_filename_scope_is_admitted(self):
        with TemporaryDirectory() as td:
            home = Path(td).resolve()
            parent = home / ".cache" / wrapper.BUILD_CACHE
            parent.mkdir(parents=True)
            snapshot = parent / "dedicated-snapshot"
            snapshot.mkdir(mode=0o700)
            pairs = snapshot / "PBS"
            pairs.mkdir(mode=0o700)
            for name in wrapper.NATIVE_PBS:
                p = pairs / name
                p.write_bytes(b"only a path/permission fixture; real core hashes separately")
                p.chmod(0o600)
            self.assertEqual(wrapper.validate_snapshot(snapshot, home), snapshot)
            extra = snapshot / "journal.json"
            extra.write_bytes(b"never import an old journal")
            with self.assertRaisesRegex(ValueError, "somente os seis"):
                wrapper.validate_snapshot(snapshot, home)
            extra.unlink()
            leaf = pairs / "moves.txt"
            leaf.chmod(0o644)
            with self.assertRaisesRegex(ValueError, "privado direto"):
                wrapper.validate_snapshot(snapshot, home)
            leaf.unlink()
            leaf.symlink_to(pairs / "pokemon.txt")
            with self.assertRaisesRegex(ValueError, "privado direto"):
                wrapper.validate_snapshot(snapshot, home)
            other = home / "foreign-snapshot"
            snapshot.rename(other)
            with self.assertRaisesRegex(ValueError, "cache privado"):
                wrapper.validate_snapshot(other, home)


if __name__ == "__main__":
    unittest.main()
