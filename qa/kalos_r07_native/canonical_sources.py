"""Materialize four pinned Ruby blobs for hosted Route 7 A/B, without EOL conversion."""
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys

REVISION = re.compile(r"[0-9a-f]{40}\Z")
PRODUCT = "e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75"


@dataclass(frozen=True)
class Pin:
    path: str
    blob: str
    size: int
    sha: str


STOCK_REGION = Pin(
    "scripts/regions/KalosRouteSeven.rb",
    "03a65cfce8a913091378a3c788c3511bd7d92f04",4917,
    "b0ac8b133e6ef91a09974cb5fee8647a4ad47f2878c785ebb94bfb4357c660b5",
)
SCOPE_PINS = (
    STOCK_REGION,
    Pin("qa/kalos_r07_native/identity_candidate/Journey.rb",
        "903788fce25048bacc45a6f90db4a7dcafc4e62c",6577,
        "14d8244e6dcc8adbc640a64ca4b15982660c450ef5f4151a0e052e4bf646d550"),
    Pin("qa/kalos_r07_native/identity_candidate/KalosRouteSeven.rb",
        "7313d69b73cd2bca761b1df97adc0c8a7ac2e472",6178,
        "498cdee06d7179198b4ee98bcbe8f84c57306a0a39abfc2c7ea96d35ea4b4415"),
)
PRODUCT_PIN = Pin(
    "scripts/battle_polish/Journey.rb",
    "3e4e0aa16a3bd3a1bb37de11b9cec8ed5ffc1bb4",6363,
    "27d8669a05baa58ee273b7bea4ebf3cc9f1158ba2b4478c4e5bf83d853b44489",
)


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def git_binary(repository,*args):
    # No PowerShell capture, text=True, decoding, strip or recoding is
    # applied to the actual blob. Git metadata alone is decoded as ASCII.
    return subprocess.check_output(("git","-C",str(repository),*args),timeout=45)


def require_head(repository,expected):
    need(REVISION.fullmatch(expected) is not None,"Expected a complete commit SHA")
    actual=git_binary(repository,"rev-parse","--verify","HEAD^{commit}").decode("ascii").strip()
    need(actual==expected,"Unexpected checked-out commit: "+actual)


def expected_bytes(repository,revision,pin):
    object_name=revision+":"+pin.path
    tree_blob=git_binary(repository,"rev-parse","--verify",object_name).decode("ascii").strip()
    need(tree_blob==pin.blob,f"Unexpected Git object for {pin.path}: {tree_blob}")
    raw=git_binary(repository,"cat-file","blob",tree_blob)
    got=sha256(raw).hexdigest()
    need((len(raw),got)==(pin.size,pin.sha),
         f"Unexpected binary Git object for {pin.path}: bytes={len(raw)} sha256={got}")
    print(f"R07_GIT_BLOB_PIN commit={revision} file={pin.path} blob={tree_blob} bytes={len(raw)} sha256={got}",
          flush=True)
    return raw


def check_plain(path):
    need(path.is_file() and path.resolve(strict=True)==path.absolute() and not path.is_symlink() and
         not (getattr(path.lstat(),"st_file_attributes",0)&0x400),
         "Not a regular staging path: "+str(path))


def put_exact(repository,output,pin,raw):
    existing=repository/pin.path
    check_plain(existing)
    current=existing.read_bytes()
    if current != raw:
        count=current.count(b"\r\n")
        print(f"R07_WORKTREE_NOT_RAW file={pin.path} bytes={len(current)} sha256={sha256(current).hexdigest()} crlf={count}",
              flush=True)
    target=output/pin.path
    check_plain(target)
    saved=target.with_name(target.name+".canonical-qa-tmp")
    created=False
    try:
        with saved.open("xb") as fp:
            created=True
            fp.write(raw)
        saved.replace(target)
    finally:
        if created and saved.is_file() and not saved.is_symlink():
            saved.unlink()
    verified=target.read_bytes()
    need(verified==raw,"Canonical bytes were not preserved: "+pin.path)
    print(f"R07_MATERIALIZED_EXACT file={pin.path} bytes={len(verified)} sha256={sha256(verified).hexdigest()}",
          flush=True)


def stage(mode,repository,revision,target):
    repository=repository.resolve(strict=True)
    target=target.resolve(strict=True)
    require_head(repository,revision)
    if mode=="qa":
        need(revision==os.environ["GITHUB_SHA"] and repository.name=="scope" and
             target==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"kalos-r07-snorlax-tools",
             "Wrong hosted QA checkout/shelf")
        pins=SCOPE_PINS
    else:
        need(mode=="product" and revision==PRODUCT and repository==target and
             repository==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True),
             "Wrong exact published product checkout")
        pins=(PRODUCT_PIN,)
    all_raw={pin:expected_bytes(repository,revision,pin) for pin in pins}
    for pin,raw in all_raw.items():
        put_exact(repository,target,pin,raw)


if __name__=="__main__":
    need(len(sys.argv)==5 and os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","Hosted QA checkout only")
    stage(sys.argv[1],Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
