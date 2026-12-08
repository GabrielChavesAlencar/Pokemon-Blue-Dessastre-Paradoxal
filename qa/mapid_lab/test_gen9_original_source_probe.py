from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from qa.mapid_lab import gen9_original_source_probe as probe

RAR = b"Rar!\x1a\x07\x01\x00" + b"owned synthetic payload"
HTML = b'<a id="downloadButton" href="https://download1.mediafire.com/p/file.rar">test</a>'


class SourceProbeTests(TestCase):
    def fixture(self, *responses):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        target = Path(temp.name) / "original.rar"
        opener = mock.Mock()
        opener.open.side_effect = [BytesIO(data) for data in responses]
        self.enterContext(mock.patch.object(probe,"GEN9_SHA256",sha256(RAR).hexdigest()))
        return target, opener

    def test_direct_rar_never_parses_or_redownloads(self):
        target, opener = self.fixture(RAR)
        mode, _, size = probe.fetch_original(target,opener=opener)
        self.assertEqual((mode,size,opener.open.call_count,target.read_bytes()),("direct",len(RAR),1,RAR))

    def test_html_requests_only_original_trusted_download_link(self):
        target, opener = self.fixture(HTML,RAR)
        mode, _, size = probe.fetch_original(target,opener=opener)
        self.assertEqual((mode,size,target.read_bytes()),("html",len(RAR),RAR))
        self.assertEqual(opener.open.call_args.args[0].full_url,"https://download1.mediafire.com/p/file.rar")

    def test_wrong_digest_is_removed_and_fallback_checks_the_same_sha(self):
        target, opener = self.fixture(RAR+b"extra",RAR)
        mode, origin, _ = probe.fetch_original(target,opener=opener)
        self.assertEqual((mode,origin,target.read_bytes()),("direct","www.mediafire.com",RAR))

    def test_external_and_duplicate_links_refused(self):
        for document in (HTML+HTML,HTML.replace(b"download1.mediafire.com",b"download1.mediafire.com.invalid")):
            with self.assertRaisesRegex(ValueError,"unique trusted"):
                probe.html_download_link(document)

    def test_size_guard_and_preexisting_file(self):
        target, _ = self.fixture()
        with mock.patch.object(probe,"ARCHIVE_LIMIT",9):
            with self.assertRaisesRegex(ValueError,"exceeds limit"):
                probe.write_verified(BytesIO(RAR[8:]),RAR[:8],target,digest=probe.GEN9_SHA256)
        self.assertFalse(target.exists())
        target.write_bytes(b"preserved")
        with self.assertRaises(FileExistsError):
            probe.write_verified(BytesIO(RAR[8:]),RAR[:8],target,digest=probe.GEN9_SHA256)
        self.assertEqual(target.read_bytes(),b"preserved")
