"""Scope and checkout provenance contracts for the W09 native generator."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from windows_install_fixture_source import BRANCH, DONOR, NAME, REPO, clean_git_env, origin


class FixtureSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runner=Path(self.temp.name).resolve(strict=True)
        self.install=self.runner/"w07b2a-install"/NAME/"runtime"
        self.checkout=self.runner/"w09-source"/NAME/"runtime"
        self.install.mkdir(parents=True)
        (self.checkout/".git").mkdir(parents=True)
        self.scope=dict(runner_windows=True,actions="true",repo=REPO,ref=BRANCH)

    def call(self,tree=None,head=DONOR,extras=None):
        scope={**self.scope,**(extras or {})}
        result=[subprocess.CompletedProcess([],0,str(tree or self.checkout)+"\n"),
                subprocess.CompletedProcess([],0,head+"\n")]
        with patch("windows_install_fixture_source.subprocess.run",side_effect=result) as git:
            output=origin(self.install,self.runner,DONOR,**scope)
        return output,git

    def test_uses_only_exact_owned_checkout_and_never_installed_runtime_for_git(self):
        result,git=self.call()
        self.assertEqual(result,self.checkout)
        self.assertTrue(all(c.args[0][2]==str(self.checkout) for c in git.call_args_list))
        self.assertFalse((self.install/".git").exists())

    def test_scope_and_different_branch_refused_before_git(self):
        with self.assertRaisesRegex(ValueError,"scope_refused"):
            self.call(extras={"ref":"refs/heads/main"})

    def test_wrong_public_sha_refused(self):
        with self.assertRaisesRegex(ValueError,"checkout_commit_mismatch"):
            self.call(head="0"*40)

    def test_git_cannot_resolve_to_installed_or_unrelated_root(self):
        with self.assertRaisesRegex(ValueError,"checkout_commit_mismatch"):
            self.call(tree=self.install)

    def test_installed_git_metadata_refused(self):
        (self.install/".git").mkdir()
        with self.assertRaisesRegex(ValueError,"metadata_in_install"):
            self.call()

    def test_wrong_runtime_path_refused(self):
        self.install=self.checkout
        with self.assertRaisesRegex(ValueError,"install_path_mismatch"):
            self.call()

    def test_git_context_environment_not_forwarded(self):
        with patch.dict(os.environ,{"GIT_DIR":"bad","Git_Work_Tree":"bad","PATH":"test"},clear=True):
            self.assertEqual(clean_git_env(),{"PATH":"test"})


if __name__=="__main__":
    unittest.main()
