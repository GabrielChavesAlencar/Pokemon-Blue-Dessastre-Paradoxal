"""Simulate Termux SELinux that forbids fd opens of system ancestors."""
import errno
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qa.mapid_lab.android_integrated_path_anchors import WORK_CACHE
from qa.mapid_lab import android_integrated_path_anchors as a
from qa.mapid_lab.android_integrated_compile_handoff import absolute_dir
from qa.mapid_lab.android_integrated_compile_receipt import directory
from qa.mapid_lab.android_compiler_output_receipt import collect_private_before, PAIR
from qa.mapid_lab.test_android_compiler_output_receipt import sample


class RootRestricted(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name).resolve()
        self.home=root/"data"/"runas"/"home"
        self.shared=root/"storage"/"Download"
        self.home.mkdir(mode=0o700,parents=True)
        self.shared.mkdir(mode=0o700,parents=True)
        self.cache=self.home/".cache"/WORK_CACHE
        self.work=self.cache/"session"/"workshop"
        self.work.mkdir(mode=0o700,parents=True)
        self.public=self.shared/"Candidate"
        self.public.mkdir()
        self.root=root
        self.signed=[]
        self.open=os.open

        def open_fd(path,flags,*args,**kwargs):
            if flags & os.O_DIRECTORY and kwargs.get("dir_fd") is None:
                pathname=Path(path)
                self.signed.append(pathname)
                if pathname not in (self.home,self.shared):
                    raise PermissionError(errno.EACCES,"Android refuses ancestor read",path)
            return self.open(path,flags,*args,**kwargs)
        self.patch=patch.object(a,"_termux_anchors",return_value=((self.shared,self.shared,False),(self.home,self.cache,True)))
        self.os_patch=patch.object(os,"open",side_effect=open_fd)

    def test_both_real_entry_helpers_skip_ancestors(self):
        sub=self.work/"Data"
        sub.mkdir()
        for rel in PAIR:
            (self.work/rel).write_bytes(sample(rel))
        with self.patch,self.os_patch:
            output=collect_private_before(self.work)
            self.assertTrue(all(output[p] for p in PAIR))
            for opener,folder in ((directory,self.work),(absolute_dir,self.public),(absolute_dir,self.shared)):
                with opener(folder) as fd:
                    self.assertEqual(os.fstat(fd).st_ino,folder.stat().st_ino)
        self.assertEqual(set(self.signed),{self.home,self.shared})

    def test_symlink_within_scope_fails_without_target_scan(self):
        link=self.cache/"link"
        link.symlink_to(self.public,target_is_directory=True)
        with self.patch,self.os_patch:
            for opener in (absolute_dir,directory):
                with self.assertRaises(OSError), opener(link):
                    self.fail("opened linked subdirectory")

    def test_out_of_scope_and_parent_escape_never_open(self):
        with self.patch,self.os_patch:
            for target in (self.root,self.home/"unrelated",self.shared/"nested"/".."/"outside"):
                with self.subTest(target=target),self.assertRaises(ValueError),directory(target):
                    self.fail("opened outside scope")
        self.assertEqual(self.signed,[])

    def test_linked_shared_anchor_and_insecure_home_are_refused(self):
        linked=self.root/"Legacy"
        linked.symlink_to(self.shared,target_is_directory=True)
        with patch.object(a,"_termux_anchors",return_value=((linked,linked,False),)),self.os_patch:
            with self.assertRaisesRegex(ValueError,"raiz"), absolute_dir(linked):
                self.fail("opened indirect shared anchor")
        self.home.chmod(0o755)
        with self.patch,self.os_patch:
            with self.assertRaisesRegex(ValueError,"privada"), directory(self.work):
                self.fail("opened insecure home")
