import hashlib
from pathlib import Path
import tempfile
import unittest

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source


class AuthorPreviewTests(unittest.TestCase):
    def test_manifest_uses_new_revision_not_private_receipt(self):
        value = preview.compatible_manifest({str(i): f"JOHTO_MAP_{i}" for i in geometry.MAP_IDS})
        self.assertFalse(value["import_enabled"])
        self.assertFalse(value["source"]["distribution_approved"])
        self.assertEqual(value["source"]["archive_sha256"], source.SHA256)
        self.assertEqual(set(value["source"]["accepted_missing_mapinfo_ids"]), {*range(1,79),153})
        self.assertFalse(set(geometry.MAP_IDS) & set(value["source"]["accepted_missing_mapinfo_ids"]))
        with self.assertRaises(source.SourceError):
            preview.compatible_manifest({"79": "JOHTO_NEW_BARK"})

    def test_exact_file_precondition_and_symlink_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d).resolve()
            p = d/"data"
            p.write_bytes(b"good")
            dig=hashlib.sha256(b"good").hexdigest()
            preview.checked_file(p,dig,4)
            for sha, size in [(dig,5),("0"*64,4)]:
                with self.assertRaises(source.SourceError):
                    preview.checked_file(p,sha,size)
            if hasattr(p, "symlink_to"):
                try:
                    (d/"linked").symlink_to(p)
                except OSError:
                    return
                with self.assertRaises(source.SourceError):
                    preview.checked_file(d/"linked",dig,4)

    def test_native_baseline_requires_all_map_bytes(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            game=Path(d).resolve()
            data=game/"Data"
            data.mkdir()
            m=data/"Map001.rxdata"
            m.write_bytes(b"map")
            dig=hashlib.sha256(b"map").hexdigest()
            combined=hashlib.sha256(f"{m.name} {dig}\n".encode()).hexdigest()
            with patch.multiple(preview,BASE_HASHES={},BASE_MAP_COUNT=1,BASE_MAP_LIST_SHA=combined):
                self.assertEqual(preview.ensure_base(game),combined)
                m.write_bytes(b"bad")
                with self.assertRaises(source.SourceError):
                    preview.ensure_base(game)
                m.unlink()
                with self.assertRaises(source.SourceError):
                    preview.ensure_base(game)
