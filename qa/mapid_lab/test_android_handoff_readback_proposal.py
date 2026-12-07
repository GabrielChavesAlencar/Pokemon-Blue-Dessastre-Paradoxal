"""No Android/FUSE device; simulate only independent metadata views on Linux."""
import hashlib
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from qa.mapid_lab import android_integrated_compile_handoff as original
from qa.mapid_lab.android_handoff_readback_proposal import confirmed_shared_readback


class StatView:
    def __init__(self, actual, **changes):
        self.actual = actual
        self.changes = changes

    def __getattr__(self, key):
        return self.changes[key] if key in self.changes else getattr(self.actual,key)


class SharedReadbackProposal(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="fuse-stat-simulation-")
        self.addCleanup(t.cleanup)
        self.folder = Path(t.name)
        self.leaf = "synthetic track.ogg"
        self.rel = "Audio/BGM/"+self.leaf
        self.path = self.folder/self.leaf
        self.raw = b"synthetic approved fixture" * 241
        self.path.write_bytes(self.raw)
        self.fd = os.open(self.folder,os.O_DIRECTORY|os.O_RDONLY)
        self.addCleanup(os.close,self.fd)
        self.expected = {"size":len(self.raw),"sha256":hashlib.sha256(self.raw).hexdigest()}
        self.stat = os.stat
        self.named_reads = 0

    def named_view(self, change):
        def hook(path, *args, **kw):
            original_result = self.stat(path,*args,**kw)
            if path == self.leaf and kw.get("dir_fd") == self.fd:
                self.named_reads += 1
                return change(original_result,self.named_reads)
            return original_result
        return patch.object(os,"stat",side_effect=hook)

    def read(self, **kw):
        return confirmed_shared_readback(self.fd,self.leaf,self.rel,kw.get("expected",self.expected),
                                         phase=kw.get("phase","public after copy"))

    @staticmethod
    def times(st,*_):
        return StatView(st,st_mtime_ns=st.st_mtime_ns+1_000_000,st_ctime_ns=st.st_ctime_ns+1_000_000)

    def test_reproduce_exact_old_error_then_accept_only_exact_public_bytes(self):
        with self.named_view(self.times):
            with self.assertRaisesRegex(ValueError,"compile input changed.*: Audio/BGM/"):
                original.fingerprint(self.fd,self.leaf,self.rel)
            result=self.read()
        self.assertEqual(result,{"record":self.expected,"timestamp_only_disagreement":True,"reads":2})
        self.assertEqual(self.named_reads,3)
        self.assertEqual(self.path.read_bytes(),self.raw)

    def test_without_drift_only_one_complete_read_is_needed(self):
        self.assertEqual(self.read(),{"record":self.expected,"timestamp_only_disagreement":False,"reads":1})

    def test_same_size_changed_content_never_retries_or_gets_promoted(self):
        self.path.write_bytes(b"x"+self.raw[1:])
        with self.named_view(self.times), self.assertRaisesRegex(ValueError,"content SHA-256"):
            self.read()
        self.assertEqual(self.named_reads,1)

    def test_inode_size_link_and_regular_indicators_never_degrade_to_digest_only(self):
        cases = {
            "file identity changed": lambda s: StatView(s,st_ino=s.st_ino+1),
            "file size differs": lambda s: StatView(s,st_size=s.st_size-1),
            "indirect": lambda s: StatView(s,st_nlink=2),
            "no longer regular": lambda s: StatView(s,st_mode=stat.S_IFLNK|0o777),
        }
        for message, modify in cases.items():
            with self.subTest(message=message):
                self.named_reads=0
                with self.named_view(lambda st,_:modify(st)), self.assertRaisesRegex(ValueError,message):
                    self.read(phase="public resume recheck")
                self.assertEqual(self.named_reads,1)

    def test_second_read_remains_bound_to_the_first_inode(self):
        sibling=self.folder/"same contents but different inode"
        sibling.write_bytes(self.raw)
        def replaced(st,count):
            if count == 1:
                os.replace(sibling,self.path)
                return self.times(st)  # Model a cached first named stat.
            return st
        with self.named_view(replaced), self.assertRaisesRegex(ValueError,"opened inode differs"):
            self.read()
        self.assertEqual(self.named_reads,1)

    def test_never_applied_to_private_input_or_without_expected_record(self):
        with patch.object(os,"open",side_effect=AssertionError("no reads allowed")):
            with self.assertRaisesRegex(ValueError,"owned shared storage"):
                self.read(phase="private inventory")
            with self.assertRaisesRegex(ValueError,"authenticated"):
                self.read(expected=None)

    def test_symlink_is_not_a_metadata_view_discrepancy(self):
        other=self.folder/"other record"
        other.write_bytes(self.raw)
        self.path.unlink()
        self.path.symlink_to(other)
        with self.assertRaises(OSError):
            self.read()
