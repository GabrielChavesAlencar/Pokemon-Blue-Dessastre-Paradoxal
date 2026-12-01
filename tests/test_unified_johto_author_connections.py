import hashlib
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_connections as conns
from qa.unified_campaign import johto_author_source as source


class AuthorConnectionsTests(unittest.TestCase):
    @staticmethod
    def fixture(johto):
        old_kanto=b"2,West,0,3,East,0\r\n"*69
        return b"\xef\xbb\xbf#source\r\n"+old_kanto+johto

    def parse(self,raw):
        with patch.multiple(conns,LENGTH=len(raw),DIGEST=hashlib.sha256(raw).hexdigest()):
            return conns.authored_graph(raw)

    def test_only_author_johto_edges_not_compiled_or_installable(self):
        local=b"79,West,13,104,East,0\r\n"+b"".join(
            f"79,South,{i},80,North,0\r\n".encode() for i in range(41))
        result=self.parse(self.fixture(local))
        self.assertEqual(len(result["connections"]),42)
        self.assertEqual(result["connections"][0]["from_id"],79)
        self.assertEqual(result["connections"][0]["from_offset"],13)
        self.assertFalse(result["can_install"])

    def test_unknown_routes_duplicates_and_cross_region_edges_fail_closed(self):
        for row in [b"79,West,0,3,East,0",b"79,North,0,80,North,0",
                    b"79,East,0,79,West,0",b"79,East,location,80,West,0",
                    b"79,East,0,80,West,0\r\n80,West,0,79,East,0"]:
            with self.subTest(row=row), self.assertRaises(source.SourceError):
                self.parse(self.fixture(row))
        with self.assertRaises(source.SourceError):
            conns.authored_graph(self.fixture(b"79,West,13,104,East,0"))
