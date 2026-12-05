"""No-network fixture tests for the read-only source diagnostic."""
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from qa.mapid_lab import probe_johto_official_sources as probe


class JohtoOfficialProbe(unittest.TestCase):
    def test_archive_always_calls_existing_exact_verifier(self):
        with patch.object(probe.archive, "download", return_value=b"fixture") as fetch, \
                patch.object(probe.archive, "verify") as verify:
            self.assertEqual(probe.archive_status(), ("archive_integrity", "verified"))
            self.assertIn("opener", fetch.call_args.kwargs)
            self.assertIn("transform", fetch.call_args.kwargs)
            verify.assert_called_once_with(b"fixture")

    def test_provider_http_phase_is_sanitized(self):
        signed = "https://gfs123n456.userstorage.mega.co.nz/secret-ticket"
        def chain(opener, transform):
            opener(probe.archive.RESOURCE)
            opener(probe.archive.API, b"json")
            opener(signed)
            raise AssertionError("must not continue past provider HTTP error")
        with patch.object(probe.archive, "download", side_effect=chain), \
                patch.object(probe.archive, "open_url", side_effect=[
                    object(), object(), HTTPError(signed, 503, "details", {}, None)
                ]):
            self.assertEqual(probe.archive_status(), ("provider_payload", "http_503"))

    def test_never_calls_installers_and_missing_either_source_blocks_gate(self):
        names = sorted(name for name, row in probe.audio.TRACKS.items() if row[2])
        def result(name, row):
            return probe.audio.Download(b"fixture" if name[5:8] != "104" else None, "timeout", 3)
        log = StringIO()
        with patch.object(probe, "archive_status", return_value=("archive_integrity", "verified")), \
                patch.object(probe.audio, "retrieve_status", side_effect=result) as retrieval, \
                patch.object(probe.audio, "preflight") as cache, \
                patch.object(probe.archive, "acquire") as archive_cache, redirect_stdout(log):
            self.assertEqual(probe.main(), 1)
            self.assertEqual({call.args[0] for call in retrieval.call_args_list}, set(names))
            cache.assert_not_called()
            archive_cache.assert_not_called()
        self.assertIn("archive=1 bgm=3/4 ready=0", log.getvalue())
        self.assertNotIn("https://", log.getvalue())


if __name__ == "__main__":
    unittest.main()
