"""Only disposable local Git + Python fixtures; no Android or real game."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from qa.mapid_lab import android_integrated_termux_bootstrap as bt


GOOD = r'''
import argparse, json, sys
from pathlib import Path
import subprocess
p=argparse.ArgumentParser()
p.add_argument("revision")
p.add_argument("--bootstrap-protocol",required=True)
p.add_argument("--project-cache",type=Path,required=True)
a=p.parse_args()
assert a.bootstrap_protocol=="1" and Path.cwd()==a.project_cache
assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==a.revision
assert a.project_cache.stat().st_mode & 0o077==0
assert (a.project_cache/".git").stat().st_mode & 0o077==0
fixture=a.project_cache.parent/"synthetic-phase"
workshop=a.project_cache.parent/"synthetic-worktree"
if not fixture.exists():
    workshop.mkdir(mode=0o700)
    subprocess.run(["git","worktree","add","--quiet","--detach",str(workshop),a.revision],check=True)
    fixture.write_text("prepare")
else:
    assert fixture.read_text()=="prepare"
    assert subprocess.check_output(["git","-C",str(workshop),"rev-parse","HEAD"],text=True).strip()==a.revision
    fixture.write_text("finish-fixture")
'''


class Counter(bt.Git):
    def __init__(self):
        super().__init__("git",local_fixture=True)
        self.events=[]
        self.stop_checkout=False

    def run(self, path, *args, **opts):
        self.events.append((path,args))
        if self.stop_checkout and args[0]=="checkout":
            self.stop_checkout=False
            raise KeyboardInterrupt
        return super().run(path,*args,**opts)


class StandaloneBootstrap(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix="standalone-qa-only-")
        self.addCleanup(t.cleanup)
        self.space=Path(t.name).resolve()
        self.source=self.space/"fixture-origin"
        self.source.mkdir()
        self.git(self.source,"init","-q","--template=")
        self.git(self.source,"config","user.email","fixture@example.invalid")
        self.git(self.source,"config","user.name","Bootstrap Fixture")
        self.entry=self.source/(bt.ENTRY.replace(".","/")+".py")
        self.entry.parent.mkdir(parents=True)
        self.entry.write_text("# intentionally old fixture\nraise RuntimeError('must not run old core')\n")
        self.commit("old fixture")
        self.old=self.git(self.source,"rev-parse","HEAD")
        self.entry.write_text(GOOD)
        (self.source/".gitignore").write_text("__pycache__/\n")
        self.commit("ready fixture")
        self.rev=self.git(self.source,"rev-parse","HEAD")
        self.base=self.space/bt.CACHE
        self.base.mkdir(mode=0o700)
        self.origin=self.source.as_uri()
        self.counter=Counter()

    @staticmethod
    def git(at,*args):
        return subprocess.check_output(["git","-C",str(at),*args],env=bt.safe_env(),text=True).strip()

    def commit(self,msg):
        self.git(self.source,"add","--all")
        self.git(self.source,"commit","-qm",msg)

    def prepare(self,rev=None):
        rev=rev or self.rev
        with bt.one_session(self.base,rev):
            return bt.checkout_owned(self.base,rev,self.counter,origin=self.origin)

    def fetch_events(self):
        return [args for _,args in self.counter.events if args[0]=="fetch"]

    def test_same_command_prepares_then_finishes_with_one_shallow_fetch(self):
        stable=self.space/"BlueMapID-Android-Integrado/Game.rxdata"
        stable.parent.mkdir()
        stable.write_bytes(b"disposable save sentinel")
        first,cached=self.prepare()
        self.assertFalse(cached)
        self.assertEqual(first,self.base/self.rev/"project")
        self.assertEqual(bt.invoke_core(first,self.rev),0)
        inode=first.stat().st_ino
        second,cached=self.prepare()
        self.assertTrue(cached)
        self.assertEqual(first,second)
        self.assertEqual(second.stat().st_ino,inode)
        self.assertEqual(bt.invoke_core(second,self.rev),0)
        self.assertEqual(len(self.fetch_events()),1)
        self.assertEqual(self.fetch_events()[0],("fetch","--quiet","--no-tags","--depth=1","origin",self.rev))
        self.assertEqual((second.parent/"synthetic-phase").read_text(),"finish-fixture")
        self.assertEqual(stable.read_bytes(),b"disposable save sentinel")

    def test_resume_after_download_before_checkout_does_not_refetch(self):
        self.counter.stop_checkout=True
        with self.assertRaises(KeyboardInterrupt):
            self.prepare()
        project,cached=self.prepare()
        self.assertFalse(cached)
        self.assertEqual(self.git(project,"rev-parse","HEAD"),self.rev)
        self.assertEqual(len(self.fetch_events()),1)

    def test_dirty_foreign_and_indirect_cache_never_gets_replaced(self):
        repo,_=self.prepare()
        dirty=repo/".gitignore"
        original=dirty.read_bytes()
        dirty.write_bytes(b"local edit, leave it")
        with self.assertRaisesRegex(ValueError,"arquivos alterados"):
            self.prepare()
        self.assertEqual(dirty.read_bytes(),b"local edit, leave it")
        dirty.write_bytes(original)
        stray=repo/"qa/__pycache__"
        stray.mkdir()
        (stray/"fake.pyc").write_bytes(b"do not load this file")
        with self.assertRaisesRegex(ValueError,"arquivos alterados"):
            self.prepare()
        (stray/"fake.pyc").unlink()
        stray.rmdir()
        self.git(repo,"config","remote.origin.url","https://example.invalid/not-official.git")
        with self.assertRaisesRegex(ValueError,"origem oficial"):
            self.prepare()
        self.assertEqual(len(self.fetch_events()),1)

    def test_old_core_is_refused_without_falling_back(self):
        # Create a separate revision with a parent; even this test fetch must be shallow.
        self.entry.write_text("raise RuntimeError('must not run old core')\n")
        self.commit("unsupported bootstrap core")
        old=self.git(self.source,"rev-parse","HEAD")
        project,_=self.prepare(old)
        with self.assertRaisesRegex(ValueError,"ainda não aceita o comando"):
            bt.invoke_core(project,old)
        self.assertFalse((project.parent/"synthetic-phase").exists())
        self.assertEqual(len(self.fetch_events()),1)

    def test_template_and_lock_fail_closed_without_network(self):
        with self.assertRaisesRegex(ValueError,"modelo de teste"):
            bt.main()
        with bt.one_session(self.base,self.rev):
            with self.assertRaisesRegex(ValueError,"Já há um comando"):
                self.prepare()
        self.assertEqual(self.fetch_events(),[])

    def test_untrusted_environment_cannot_override_subprocess_policy(self):
        with patch.dict(os.environ,{"GIT_CONFIG_COUNT":"1","GIT_DIR":"/other",
                                    "PYTHONPATH":"/unsigned", "GH_TOKEN":"unrelated"},clear=True):
            result=bt.safe_env()
        self.assertTrue({"GIT_CONFIG_COUNT","GIT_DIR","PYTHONPATH","GH_TOKEN"}.isdisjoint(result))
        self.assertEqual(result["GIT_CONFIG_GLOBAL"],"/dev/null")
