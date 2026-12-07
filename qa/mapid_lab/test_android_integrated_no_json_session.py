"""Test the durable before-record storage in a disposable private folder."""
import os
from pathlib import Path
import tempfile
from unittest import TestCase

from qa.mapid_lab import android_integrated_no_json_session as session


class PreparedRecord(TestCase):
    def test_exact_canonical_record_and_exclusive_resume(self):
        with tempfile.TemporaryDirectory() as path:
            fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
            self.addCleanup(os.close,fd)
            self.assertIsNone(session.read_prepared(fd))
            doc=dict(schema=1,source_record={},owner={},archive_b64="Zml4dHVyZQ==",files={},journal={})
            session.save_prepared(fd,doc)
            self.assertEqual(session.read_prepared(fd),doc)
            with self.assertRaises(ValueError):
                session.save_prepared(fd,dict(doc,archive_b64="ZGlmZmVyZW50"))
            self.assertEqual(session.read_prepared(fd),doc)
            (Path(path)/session.PREPARED).write_bytes(b"{ }")
            with self.assertRaises(ValueError):
                session.read_prepared(fd)

    def test_symlink_cannot_be_adopted(self):
        with tempfile.TemporaryDirectory() as path:
            root=Path(path)
            external=root/"unrelated"
            external.write_bytes(b"untouched")
            (root/session.PREPARED).symlink_to(external)
            fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
            self.addCleanup(os.close,fd)
            with self.assertRaises(OSError):
                session.read_prepared(fd)
            with self.assertRaises(ValueError):
                session.save_prepared(fd,{})
            self.assertEqual(external.read_bytes(),b"untouched")
