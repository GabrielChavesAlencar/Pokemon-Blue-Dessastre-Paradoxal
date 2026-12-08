"""Test exact receipt retry without loosening other file checks."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from qa.mapid_lab import android_integrated_compile_receipt as cr


class ScopedAndroidReceiptRead(unittest.TestCase):
    def setUp(self):
        td = self.enterContext(TemporaryDirectory())
        self.root = Path(td)
        (self.root/"Data").mkdir()
        self.path = self.root/cr.RECEIPT
        self.raw = b"compiler fixture: 42,2,2,1,20"
        self.path.write_bytes(self.raw)
        self.fd = os.open(td, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, self.fd)
        self.inode = self.path.stat().st_ino

    def drift(self, *, inode_change=False, alter_after_first_digest=False):
        real = os.fstat
        seen = 0

        def fstat(fd):
            nonlocal seen
            st = real(fd)
            if st.st_ino != self.inode:
                return st
            seen += 1
            if seen != 2:
                return st
            if alter_after_first_digest:
                self.path.write_bytes(b"x"*len(self.raw))
            names = ("st_dev", "st_ino", "st_nlink", "st_size", "st_mode", "st_mtime_ns", "st_ctime_ns")
            d = {name: getattr(st, name) for name in names}
            d["st_ino" if inode_change else "st_mtime_ns"] += 1
            return SimpleNamespace(**d)

        return patch.object(cr.os, "fstat", side_effect=fstat)

    def test_exact_second_sha_allows_timestamp_drift_in_public_receipt(self):
        with self.drift():
            self.assertIsNone(cr.observe(self.fd, cr.RECEIPT, cr.record(self.raw), android_receipt=True))

    def test_default_private_reader_stays_strict(self):
        with self.drift(), self.assertRaisesRegex(ValueError, "was replaced"):
            cr.observe(self.fd, cr.RECEIPT, cr.record(self.raw))

    def test_retry_refuses_changed_digest_or_inode(self):
        with self.drift(inode_change=True), self.assertRaisesRegex(ValueError, "was replaced"):
            cr.observe(self.fd, cr.RECEIPT, cr.record(self.raw), android_receipt=True)
        with self.drift(alter_after_first_digest=True), self.assertRaisesRegex(ValueError, "digest changed"):
            cr.observe(self.fd, cr.RECEIPT, cr.record(self.raw), android_receipt=True)

    def test_cannot_retry_unattested_or_other_input(self):
        with self.assertRaisesRegex(ValueError, "only for the attested"):
            cr.observe(self.fd, cr.RECEIPT, None, android_receipt=True)
        with self.assertRaisesRegex(ValueError, "only for the attested"):
            cr.observe(self.fd, "Data/Tilesets.rxdata", cr.record(self.raw), android_receipt=True)


if __name__ == "__main__":
    unittest.main()
