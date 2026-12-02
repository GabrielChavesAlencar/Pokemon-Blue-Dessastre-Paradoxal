"""Prove the fixed pre-install checkout for W09's separate native save generator."""
import os
from pathlib import Path
import subprocess

from windows_install_rehearsal import BRANCH, DONOR, NAME, REPO, exists, plain, require


def clean_git_env():
    return {k:v for k,v in os.environ.items() if not k.upper().startswith("GIT_")}


def origin(runtime, runner, expected_donor, *, runner_windows, actions, repo, ref):
    require(runner_windows and actions=="true" and repo==REPO and ref==BRANCH,
            "w09_fixture_repo_scope_refused")
    require(expected_donor==DONOR,"w09_fixture_donor_pin_mismatch")
    require(runtime==runner/"w07b2a-install"/NAME/"runtime","w09_fixture_install_path_mismatch")
    for d in (runner, runtime.parent.parent, runtime.parent, runtime):
        plain(d,True)
    require(not exists(runtime/".git"),"w09_fixture_git_metadata_in_install")
    checkout=runner/"w09-source"/NAME/"runtime"
    for d in (checkout.parent.parent, checkout.parent, checkout, checkout/".git"):
        plain(d,True)
    require(checkout.resolve(strict=True)==checkout and checkout!=runtime,
            "w09_fixture_checkout_alias_refused")
    env=clean_git_env()
    def git(*args):
        p=subprocess.run(["git","-C",str(checkout),"rev-parse",*args],env=env,
                         capture_output=True,timeout=10,check=False,text=True)
        require(p.returncode==0,"w09_fixture_checkout_provenance_failed")
        return p.stdout.strip()
    root=Path(git("--show-toplevel")).resolve(strict=True)
    require(root==checkout and git("HEAD")==expected_donor,"w09_fixture_checkout_commit_mismatch")
    return checkout


def checkout_for_w09(runtime,donor):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    return origin(runtime,runner,donor,runner_windows=os.name=="nt",
                  actions=os.getenv("GITHUB_ACTIONS"),repo=os.getenv("GITHUB_REPOSITORY"),
                  ref=os.getenv("GITHUB_REF"))
