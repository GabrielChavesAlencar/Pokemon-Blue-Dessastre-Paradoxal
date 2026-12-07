"""Core consumption of bootstrap cache and dispatch into a guarded test-only copy."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from qa.mapid_lab import android_integrated_termux_launcher as cli


class BootstrapCore(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home=Path(d.name).resolve()
        self.base=self.home/".cache"/cli.BOOTSTRAP_CACHE
        self.base.mkdir(mode=0o700,parents=True)
        self.cache=self.base/"t"/"project"
        self.cache.parent.mkdir(mode=0o700)
        self.cache.mkdir(mode=0o700)
        self.git(self.cache,"init","-q")
        (self.cache/".git").chmod(0o700)
        self.git(self.cache,"remote","add","origin",cli.ORIGIN)
        (self.cache/"tracked").write_bytes(b"exact version")
        self.git(self.cache,"add","--","tracked")
        self.git(self.cache,"-c","user.email=qa@example.invalid","-c","user.name=QA","commit","-qm","fixture")
        self.rev=self.git(self.cache,"rev-parse","HEAD")
        self.cache.parent.rename(self.base/self.rev)
        self.cache=self.base/self.rev/"project"
        self.owner=self.cache.parent/"bootstrap-owner.json"
        self.owner.write_bytes(cli.canonical_json(dict(schema=1,channel=cli.BOOTSTRAP_CHANNEL,
                                                       revision=self.rev,origin=cli.ORIGIN)))

    def git(self,cwd,*args):
        return subprocess.check_output(["git","-C",str(cwd),*args],text=True,timeout=30).strip()

    def test_no_remote_fetch_and_separate_worktree(self):
        checked=cli.checked_bootstrap(self.cache,self.home,self.rev)
        d=self.home/"session"
        d.mkdir(mode=0o700)
        project=d/"project"
        cli.adopt_project(checked,project,self.rev)
        self.assertEqual(self.git(project,"rev-parse","HEAD"),self.rev)
        self.assertEqual(self.git(project,"remote","get-url","origin"),cli.ORIGIN)
        (project/"tracked").write_bytes(b"local disposable workshop only")
        self.assertEqual((self.cache/"tracked").read_bytes(),b"exact version")
        self.assertEqual(cli.checked_bootstrap(self.cache,self.home,self.rev),checked)
        with self.assertRaisesRegex(ValueError,"novo e separado"):
            cli.adopt_project(checked,project,self.rev)

    def test_rejects_modified_bootstrap_and_wrong_namespace(self):
        with self.assertRaisesRegex(ValueError,"não é desta revisão"):
            cli.checked_bootstrap(self.cache,self.home,"a"*40)
        (self.cache/"untracked.py").write_text("nope")
        with self.assertRaisesRegex(ValueError,"foram alterados"):
            cli.checked_bootstrap(self.cache,self.home,self.rev)
