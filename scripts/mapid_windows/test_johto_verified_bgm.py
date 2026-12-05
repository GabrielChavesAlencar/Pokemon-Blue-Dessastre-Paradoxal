"""Verify scoped bindings and no implicit replacement, with no donor bytes."""
from contextlib import nullcontext, redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from ssl import SSLCertVerificationError
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from scripts.mapid_windows import johto_verified_bgm as bgm
from server.ruby_marshal import RubyObject


class JohtoBGM(unittest.TestCase):
    def setUp(self):
        self.index = {1039: RubyObject("RPG::MapInfo", {"@name": b"BlueLab_johto_Route 38"})}
        self.catalog = {"maps": [{"source_id": 118, "id": 1039, "title": "Route 38"}]}
        self.cue = RubyObject("RPG::AudioFile", {"@name": b""})
        self.world = RubyObject("RPG::Map", {"@autoplay_bgm": False, "@bgm": self.cue})

    def test_real_region_id_and_absence_of_native_cue_are_required(self):
        self.assertTrue(bgm.eligible(1039, self.catalog, self.index, self.world))
        self.cue.attrs["@name"] = b"Author preference"
        self.assertFalse(bgm.eligible(1039, self.catalog, self.index, self.world))
        self.index[1039].attrs["@name"] = b"Different map"
        with self.assertRaises(ValueError):
            bgm.eligible(1039, self.catalog, self.index, self.world)

    def test_elm_append_has_exact_parent_and_title(self):
        self.index[1074] = RubyObject("RPG::MapInfo", {"@name": b"BlueLab_johto_Elm Laboratory", "@parent_id": 1002})
        self.assertTrue(bgm.eligible(1074, self.catalog, self.index, self.world))
        self.index[1074].attrs["@parent_id"] = 1003
        with self.assertRaises(ValueError):
            bgm.eligible(1074, self.catalog, self.index, self.world)

    def test_map_scope_and_provenance_are_explicit(self):
        self.assertEqual(set(bgm.MAPS), {1002, 1003, 1026, 1039, 1040, 1074})
        self.assertEqual({row[2] for row in bgm.MAPS.values()}, set(bgm.TRACKS))
        self.assertEqual(bgm.MAPS[1002], (79, "New Bark Town", "HGSS 104 New Bark Town"))
        self.assertEqual(bgm.MAPS[1026], (104, "Route 29", "HGSS 109 Route 29"))
        self.assertFalse(bgm.TRACKS[bgm.ROUTE38][-1])

    def test_only_the_exact_origin_and_pin_can_activate(self):
        name = "HGSS 104 New Bark Town"
        row = bgm.TRACKS[name]
        self.assertFalse(bgm.matches(b"", row))
        self.assertFalse(bgm.matches(b"OggS" + bytes(row[0] - 4), row))
        with patch.object(bgm, "build_opener") as opener, patch.object(bgm, "sleep"):
            self.assertIsNone(bgm.retrieve(bgm.ROUTE38, bgm.TRACKS[bgm.ROUTE38]))
            opener.assert_not_called()
            opener.side_effect = TimeoutError
            self.assertIsNone(bgm.retrieve(name, row))


class FakeResponse(BytesIO):
    status = 200
    def __init__(self, raw, endpoint):
        super().__init__(raw)
        self.endpoint = endpoint

    def geturl(self):
        return self.endpoint


class SourceDiagnostics(unittest.TestCase):
    NAME = "HGSS 104 New Bark Town"
    RAW = b"OggS-synthetic-not-a-donor-recording"
    ROW = (len(RAW), sha256(RAW).hexdigest(), True)
    ENDPOINT = bgm.SOURCE + "HGSS%20104%20New%20Bark%20Town.ogg"
    SENSITIVE = "https://user:credential@example.invalid/private?signature=hidden"

    def test_transient_http_and_reset_then_exact_origin_pass(self):
        with patch.object(bgm, "build_opener") as factory, patch.object(bgm, "sleep") as nap:
            factory.return_value.open.side_effect = [
                HTTPError(self.SENSITIVE, 503, "transient", {}, None),
                URLError(ConnectionResetError(bgm.errno.ECONNRESET, self.SENSITIVE)),
                FakeResponse(self.RAW, self.ENDPOINT),
            ]
            result = bgm.retrieve_status(self.NAME, self.ROW)
        self.assertEqual(result, bgm.Download(self.RAW, "verified", 3))
        self.assertEqual([x.args[0] for x in nap.call_args_list], [1, 2])

    def test_timeout_budget_is_three_attempts(self):
        with patch.object(bgm, "build_opener") as factory, patch.object(bgm, "sleep") as nap:
            factory.return_value.open.side_effect = URLError(TimeoutError(self.SENSITIVE))
            self.assertEqual(bgm.retrieve_status(self.NAME, self.ROW), bgm.Download(None, "timeout", 3))
            self.assertEqual(factory.return_value.open.call_count, 3)
            self.assertEqual(nap.call_count, 2)

    def test_denial_redirect_and_certificate_are_not_retried(self):
        cases = [
            (HTTPError(self.SENSITIVE, 403, "denied", {}, None), "http_403"),
            (HTTPError(self.SENSITIVE, 302, "redirect", {}, None), "redirect_refused"),
            (URLError(SSLCertVerificationError(self.SENSITIVE)), "tls_certificate"),
        ]
        for failure, status in cases:
            with self.subTest(status=status), patch.object(bgm, "build_opener") as factory, patch.object(bgm, "sleep") as nap:
                factory.return_value.open.side_effect = failure
                self.assertEqual(bgm.retrieve_status(self.NAME, self.ROW), bgm.Download(None, status, 1))
                nap.assert_not_called()

    def test_wrong_origin_type_size_and_digest_are_not_retried(self):
        cases = [
            (self.RAW, self.SENSITIVE, "origin_mismatch"),
            (b"<html>404</html>", self.ENDPOINT, "not_ogg"),
            (self.RAW + b"more", self.ENDPOINT, "size_mismatch"),
            (self.RAW[:-1] + b"!", self.ENDPOINT, "sha256_mismatch"),
        ]
        for data, endpoint, status in cases:
            with self.subTest(status=status), patch.object(bgm, "build_opener") as factory, patch.object(bgm, "sleep") as nap:
                factory.return_value.open.return_value = FakeResponse(data, endpoint)
                self.assertEqual(bgm.retrieve_status(self.NAME, self.ROW), bgm.Download(None, status, 1))
                nap.assert_not_called()

    def test_good_cache_is_reused_and_bad_cache_not_overwritten(self):
        path = Mock()
        path.exists.return_value = path.is_file.return_value = True
        path.stat.return_value.st_size = len(self.RAW)
        path.read_bytes.side_effect = [self.RAW, self.RAW[:-1] + b"!"]
        with patch.object(bgm, "TRACKS", {self.NAME: self.ROW}), patch.object(bgm, "all_parents", return_value=path), \
                patch.object(bgm, "atomic") as write, patch.object(bgm, "retrieve_status") as fetch:
            self.assertEqual(bgm.from_cache(Path("/cache"), self.NAME),
                             (bgm.Download(self.RAW, "verified", 0), "cache"))
            self.assertEqual(bgm.from_cache(Path("/cache"), self.NAME),
                             (bgm.Download(None, "cache_conflict", 0), "cache"))
            write.assert_not_called()
            fetch.assert_not_called()

    def test_official_verified_cache_write_and_second_preflight_uses_it(self):
        path = Mock()
        path.exists.side_effect = [False, True]
        path.is_file.return_value = True
        path.stat.return_value.st_size = len(self.RAW)
        path.read_bytes.return_value = self.RAW
        with patch.object(bgm, "TRACKS", {self.NAME: self.ROW}), patch.object(bgm, "all_parents", return_value=path), \
                patch.object(bgm, "atomic") as write, patch.object(bgm, "retrieve_status") as fetch:
            fetch.return_value = bgm.Download(self.RAW, "verified", 1)
            self.assertEqual(bgm.from_cache(Path("/cache"), self.NAME)[1], "official")
            self.assertEqual(bgm.from_cache(Path("/cache"), self.NAME)[1], "cache")
            write.assert_called_once_with(path, self.RAW)
            fetch.assert_called_once_with(self.NAME, self.ROW)

    def test_incomplete_preflight_fails_closed_with_sanitized_track_code(self):
        expected = [name for name, row in bgm.TRACKS.items() if row[2]]
        def status(cache, name):
            return (bgm.Download(None, "http_403", 1), "official") if name == self.NAME else (
                bgm.Download(self.RAW, "verified", 0), "cache")
        log = StringIO()
        with patch.object(bgm, "cache_folder", return_value=Path("/owned")), \
                patch.object(bgm, "lock", return_value=nullcontext()), \
                patch.object(bgm, "from_cache", side_effect=status) as source, redirect_stdout(log):
            with self.assertRaisesRegex(ValueError, "104:http_403"):
                bgm.preflight(Path("/scratch"))
        self.assertEqual({row.args[1] for row in source.call_args_list}, set(expected))
        self.assertIn("track=104 from=official status=http_403 attempts=1", log.getvalue())
        self.assertNotIn("PREFLIGHT_OK", log.getvalue())
        self.assertNotIn("https://", log.getvalue())
        self.assertNotIn("credential", log.getvalue())


if __name__ == "__main__":
    unittest.main()
