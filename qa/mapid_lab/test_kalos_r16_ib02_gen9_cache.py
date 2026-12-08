"""Synthetic-only tests for the frozen restore's cache seam."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from qa.mapid_lab import kalos_r16_ib02_gen9_cache as cache


FIXTURE = b"Rar!\x1a\x07\x01\x00test only; not an original archive"
DIGEST = hashlib.sha256(FIXTURE).hexdigest()


def original_restore(recipe):
    path = recipe / "scripts/official_rules/restore.py"
    raw = path.read_bytes()
    blob = hashlib.sha1(f"blob {len(raw)}\x00".encode() + raw).hexdigest()
    if blob != cache.RESTORE_BLOB:
        raise ValueError("tests require the exact frozen restore implementation")
    spec = importlib.util.spec_from_file_location("frozen_ib02_restore", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if mod.GEN9_SHA256 != cache.GEN9_SHA256:
        raise ValueError("original restore and cache pins disagree")
    return mod


class Cache(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="ib02-contract-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.recipe = root / "recipe"
        self.bench = root / "bench"
        self.donor = self.bench / "verified-inputs" / cache.ARCHIVE
        self.recipe.mkdir()
        self.donor.parent.mkdir(parents=True)
        self.donor.write_bytes(FIXTURE)
        self.work = self.recipe / ".blue-work"
        self.target = self.work / "official-rules" / cache.ARCHIVE
        pins = patch.multiple(cache, GEN9_SHA256=DIGEST, ARCHIVE_BYTES=len(FIXTURE))
        self.addCleanup(pins.stop)
        pins.start()

    def test_exact_cache_is_at_frozen_default_without_marker(self):
        self.assertEqual(cache.stage_cache(self.recipe, self.bench), self.target)
        self.assertEqual(self.target.read_bytes(), FIXTURE)
        self.assertEqual(self.donor.read_bytes(), FIXTURE)
        self.assertEqual(list(self.target.parent.iterdir()), [self.target])

    def test_same_size_wrong_digest_clears_uncommitted_cache(self):
        self.donor.write_bytes(FIXTURE[:-1] + b"!")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            cache.stage_cache(self.recipe, self.bench)
        self.assertFalse(self.work.exists())

    def test_missing_and_wrong_format_dont_touch_recipe(self):
        self.donor.unlink()
        with self.assertRaisesRegex(ValueError, "absent"):
            cache.stage_cache(self.recipe, self.bench)
        self.assertFalse(self.work.exists())
        self.donor.write_bytes(b"x" + FIXTURE[1:])
        with self.assertRaisesRegex(ValueError, "not a RAR"):
            cache.stage_cache(self.recipe, self.bench)
        self.assertFalse(self.work.exists())
        self.donor.write_bytes(FIXTURE[:-1])
        with self.assertRaisesRegex(ValueError, "byte count"):
            cache.stage_cache(self.recipe, self.bench)
        self.assertFalse(self.work.exists())

    def test_redirect_or_shared_inode_refused(self):
        dest = self.bench / "external"
        self.donor.rename(dest)
        self.donor.symlink_to(dest)
        with self.assertRaisesRegex(ValueError, "redirected"):
            cache.stage_cache(self.recipe, self.bench)
        self.donor.unlink()
        os.link(dest, self.donor)
        with self.assertRaisesRegex(ValueError, "input type"):
            cache.stage_cache(self.recipe, self.bench)
        self.assertFalse(self.work.exists())

    def test_existing_state_is_not_trusted_or_modified(self):
        self.target.parent.mkdir(parents=True)
        marker = self.target.parent / "references.json"
        marker.write_text("old")
        with self.assertRaisesRegex(ValueError, "not clean"):
            cache.stage_cache(self.recipe, self.bench)
        self.assertEqual(marker.read_text(), "old")
        self.assertFalse(self.target.exists())

    def test_shim_chooses_real_bsdtar_then_restores_path_after_error(self):
        previous = os.environ.get("PATH")
        bsdtar = Path(shutil.which("bsdtar")).resolve()
        with self.assertRaisesRegex(RuntimeError, "fixture"):
            with cache.bsd_tar_for_frozen_restore(self.bench):
                self.assertEqual(Path(shutil.which("tar")).resolve(), bsdtar)
                raise RuntimeError("fixture")
        self.assertEqual(os.environ.get("PATH"), previous)
        self.assertFalse((self.bench / "frozen-restore-bin").exists())

    def test_frozen_restore_rechecks_copy_and_uses_bsd_tar_without_network(self):
        cache.stage_cache(self.recipe, self.bench)
        work = self.target.parent
        essentials = work / "essentials-v21.1.zip"
        with ZipFile(essentials, "w") as z:
            z.writestr("stock/Data/Scripts/fixture.rb", "# fixture")
        essentials_sha = hashlib.sha256(essentials.read_bytes()).hexdigest()
        with cache.bsd_tar_for_frozen_restore(self.bench):
            with patch.multiple(FROZEN, GEN9_SHA256=DIGEST, ESSENTIALS_SHA256=essentials_sha), \
                 patch.object(FROZEN, "download", side_effect=AssertionError("attempted download")) as download, \
                 patch.object(FROZEN, "gen9_download_url", side_effect=AssertionError("refused unverified cache")) as url, \
                 patch.object(FROZEN.subprocess, "run") as extract:
                FROZEN.references(work)
                extract.assert_called_once_with(
                    [str(self.bench / "frozen-restore-bin/tar"), "-xf", str(self.target),
                     "-C", str(work / "gen9-reference"), "Plugins", "PBS"], check=True)
                download.assert_not_called()
                url.assert_not_called()
                (work / "references.json").unlink()  # Synthetic test only: cannot shortcut.
                self.target.write_bytes(FIXTURE[:-1] + b"!")
                with self.assertRaisesRegex(AssertionError, "refused unverified cache"):
                    FROZEN.references(work)
                self.assertEqual(extract.call_count, 1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m qa.mapid_lab.test_kalos_r16_ib02_gen9_cache FROZEN_RECIPE")
    FROZEN = original_restore(Path(sys.argv.pop()).resolve())
    unittest.main(verbosity=2)
