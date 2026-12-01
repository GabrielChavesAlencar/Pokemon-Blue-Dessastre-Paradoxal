import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_geometry as geo
from qa.unified_campaign import johto_author_source as src


class GeometryTest(unittest.TestCase):
    def test_manifest_only_geometry_and_full_johto_scope(self):
        m = geo.reviewed()
        self.assertEqual(len(m), 90)
        self.assertEqual(len(geo.MAP_IDS), 74)
        self.assertTrue(all(k in geo.DATA or geo.PNG.fullmatch(k) for k in m))
        self.assertNotIn("Graphics/Autotiles/R49Water.png", m)
        self.assertNotIn("Data/Scripts.rxdata", m)
        self.assertNotIn("Data/Map153.rxdata", m)

    def test_hashes_bind_member_order_and_all_bytes(self):
        def item(b):
            return [len(b),hashlib.sha256(b).hexdigest()]
        rows = {"Data/Map079.rxdata": item(b"abc"), "Data/Map080.rxdata": item(b"xyz")}
        self.assertEqual(geo.checked_stream(b"abcxyz", rows)["Data/Map080.rxdata"], b"xyz")
        for wrong in [b"abc", b"xyzabc", b"abcxYz", b"abcxyz!"]:
            with self.subTest(wrong=wrong), self.assertRaises(src.SourceError):
                geo.checked_stream(wrong, rows)

    def test_invalid_stream_does_not_create_tree(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(src,"acquire",return_value=Path(tmp)/"source.7z"):
            with self.assertRaises(src.SourceError):
                geo.prepare(Path(tmp).resolve(),read=lambda *_:b"wrong")
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_no_overwrite_and_readiness_false(self):
        raw = b"abcdefgh"
        rows = {"Data/Map079.rxdata": [len(raw), hashlib.sha256(raw).hexdigest()]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(geo,"reviewed",return_value=rows), \
             patch.object(src,"acquire",return_value=Path(tmp)/"source.7z"):
            def read(archive,members):
                self.assertEqual(members,[geo.ROOT+"/Data/Map079.rxdata"])
                return raw
            target=geo.prepare(Path(tmp).resolve(),read=read)
            self.assertEqual((target/"Data/Map079.rxdata").read_bytes(),raw)
            state=json.loads((target/"source-receipt.json").read_text())
            self.assertFalse(state["native_gameplay_verified"])
            self.assertEqual(state["status"],"GEOMETRY_ONLY_NOT_INSTALLABLE")
            with self.assertRaises(FileExistsError):
                geo.prepare(Path(tmp).resolve(),read=read)
            self.assertTrue((target/"Data/Map079.rxdata").is_file())
