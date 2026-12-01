import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from qa.unified_campaign import johto_author_source as source


class OfficialSourceTest(unittest.TestCase):
    raw = source.MAGIC + b"synthetic map archive"
    fragment = base64.urlsafe_b64encode(bytes(range(32))).decode().rstrip("=")
    author = f"https://mega.nz/file/{source.FILE_ID}#{fragment}"
    endpoint = "https://gfs204n172.userstorage.mega.co.nz/public-example"

    def fixture(self):
        return patch.multiple(source, SIZE=len(self.raw), SHA256=hashlib.sha256(self.raw).hexdigest())

    def test_download_only_via_author_api_and_pinned_host(self):
        history = []

        def open_mock(url, body=None):
            history.append(url)
            if url == source.RESOURCE:
                raise HTTPError(url, 301, "Moved", {"Location": self.author}, BytesIO())
            if url == source.API:
                self.assertEqual(json.loads(body)[0]["p"], source.FILE_ID)
                return BytesIO(json.dumps([dict(s=len(self.raw), g=self.endpoint)]).encode())
            self.assertEqual(url, self.endpoint)
            return BytesIO(self.raw)

        with self.fixture():
            decoded = source.download(open_mock, lambda raw, key, nonce: raw)
        self.assertEqual(decoded, self.raw)
        self.assertEqual(history, [source.RESOURCE, source.API, self.endpoint])

    def test_changed_public_identifier_or_redirect_is_refused(self):
        for value in [self.author.replace("mega.nz", "other.example"),
                      self.author.replace(source.FILE_ID, "not-the-author-id"), self.author.split("#")[0]]:
            with self.subTest(value=value), self.assertRaises(source.SourceError):
                source.public_key(value)

    def test_invalid_payload_and_redirect_are_never_cached(self):
        with self.fixture(), tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp).resolve()
            with self.assertRaises(source.SourceError):
                source.acquire(cache, lambda: self.raw[:-1] + b"!")
            self.assertEqual(list(cache.iterdir()), [])
            with self.assertRaises(source.SourceError):
                source.content_url(BytesIO(json.dumps([dict(s=len(self.raw), g="https://other.example/a")]).encode()))

    def test_cache_reused_and_modified_content_is_rejected(self):
        with self.fixture(), tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp).resolve()
            path = source.acquire(cache, lambda: self.raw)
            self.assertEqual(path.read_bytes(), self.raw)
            self.assertEqual(source.acquire(cache, lambda: self.fail("cache missed")), path)
            path.write_bytes(self.raw[:-1] + b"!")
            with self.assertRaises(source.SourceError):
                source.acquire(cache)
