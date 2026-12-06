"""Confirm that UN04 never wrote outside the authorized Unova-only paths."""
import json
import os
from pathlib import Path
import subprocess

BASE="111c49fc7f7c8e71a8c6f907f085dac8f6eff0a5"
ALLOWED=(".github/workflows/mapid-unova-","qa/unova_campaign/","docs/unova/")
PROTECTED=("main","installer","site","data/regions","qa/mapid_lab/extended_registry.json")

def git(*args):
    return subprocess.check_output(["git",*args],timeout=20).decode("utf-8").strip()

def audit():
    if os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("GITHUB_REPOSITORY") not in (
        "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",) or os.getenv("GITHUB_REF")!=            "refs/heads/qa/mapid-unova-campaign-unified":
        raise RuntimeError("hosted Unova QA only")
    root=Path(git("rev-parse","--show-toplevel")).resolve()
    if root!=Path(os.environ["GITHUB_WORKSPACE"]).resolve():
        raise RuntimeError("unexpected workspace")
    sha=git("rev-parse","HEAD")
    if sha!=os.environ["GITHUB_SHA"]:
        raise RuntimeError("wrong checkout revision")
    if subprocess.run(["git","merge-base","--is-ancestor",BASE,sha],timeout=10).returncode:
        raise RuntimeError("branch no longer contains UN03 acceptance")
    raw=subprocess.check_output(["git","diff","--name-only","-z",BASE,sha],timeout=20)
    names=set(raw.decode("utf-8").strip("\0").split("\0"))
    extras=sorted(p for p in names if not p.startswith(ALLOWED))
    if extras:
        raise RuntimeError("unexpected paths changed: "+", ".join(extras))
    if git("status","--porcelain"):
        raise RuntimeError("scope audit changed the worktree")
    return {"base_accepted_un03":BASE,"sha":sha,"modified_paths":len(names),
            "only_unova_branch_paths":True,"protected_prefixes_unchanged":list(PROTECTED[1:]),
            "profile_changed":False,"first_party_release":False,"candidate_acceptance":False}

if __name__=="__main__":
    print("UNOVA_UN04_BRANCH_SCOPE_BASELINE_PRESERVED_SOURCE_ONLY",
          json.dumps(audit(),sort_keys=True))
