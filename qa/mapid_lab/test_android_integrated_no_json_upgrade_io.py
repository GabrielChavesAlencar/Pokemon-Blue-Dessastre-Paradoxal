"""Disposable filesystem tests of exact recovery replacements and checkpoints."""
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

from qa.mapid_lab import android_integrated_no_json_upgrade as up
from qa.mapid_lab import android_integrated_no_json_upgrade_io as io


class FilesystemRecovery(TestCase):
    def exercise(self, stop, *, deny_replace=False):
        request=b"a"*32+b","+b"b"*64
        plan=up.UpgradePlan({}, {up.REQUEST:up.record(request)}, "new",
                            (up.Replacement(up.ARCHIVE,b"old ruby",b"new ruby"),
                             up.Replacement(up.OWNER,b"old owner",b"new owner"),
                             up.Replacement(up.HANDOFF,b"old handoff",b"new handoff")))
        steps=up.transaction_steps(plan,{"inventory":"old"},request)
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            base=Path(tmp)
            roots={name:base/name for name in io.PATHS}
            for path in roots.values():
                (path/"Data").mkdir(parents=True)
            fds={name:os.open(path,os.O_RDONLY|os.O_DIRECTORY) for name,path in roots.items()}
            for fd in fds.values():
                stack.callback(os.close,fd)
            public=roots["public"]
            unrelated=public/"Data/Game.rxdata"
            unrelated.write_bytes(b"save must not be read or changed")
            for location,op in steps[:-1]:
                (roots[location]/op.path).write_bytes(op.before)
            checks=[]
            def verify():
                checks.append(1)
                self.assertEqual((public/up.ARCHIVE).read_bytes(),b"new ruby")
                self.assertEqual((public/up.HANDOFF).read_bytes(),b"new handoff")
                self.assertEqual((roots["journal"]/"state.json").read_bytes(),up.canonical_json({"inventory":"new"}))
            if deny_replace:
                with patch.object(io.os,"replace",side_effect=PermissionError("fixture FUSE denial")):
                    with self.assertRaises(PermissionError):
                        io.apply(fds,steps,before_resume=verify)
                self.assertEqual((public/up.REQUEST).read_bytes(),request)
                self.assertEqual((public/up.ARCHIVE).read_bytes(),b"old ruby")
                self.assertFalse(list(public.rglob(".blue-mapid-upgrade-*")))
                return
            count=0
            def interrupted(*_):
                nonlocal count
                count+=1
                if count==stop:
                    raise RuntimeError("synthetic crash after durable step")
            if stop:
                with self.assertRaisesRegex(RuntimeError,"synthetic crash"):
                    io.apply(fds,steps,before_resume=verify,checkpoint=interrupted)
                self.assertEqual((public/up.REQUEST).exists(),stop==8)
            io.apply(fds,steps,before_resume=verify)
            self.assertTrue(checks)
            self.assertEqual((public/up.REQUEST).read_bytes(),request)
            self.assertEqual(unrelated.read_bytes(),b"save must not be read or changed")
            self.assertFalse(list(base.rglob(".blue-mapid-upgrade-*")))

    def test_exact_recovery_after_every_step(self):
        for index in range(1,9):
            with self.subTest(index=index):
                self.exercise(index)

    def test_unsupported_shared_replace_does_not_mutate_workshop(self):
        self.exercise(0,deny_replace=True)
