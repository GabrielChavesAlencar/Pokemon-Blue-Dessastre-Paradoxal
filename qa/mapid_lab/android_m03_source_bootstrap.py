"""Source-only QA bootstrapping for a separate Android MapID work area.

The first-stage game intentionally stops before Main. No APK, game archive,
save, legacy updater or third-party asset is shipped with this entry point.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import secrets
import stat
import subprocess

from android_m03_compose_smoke import shared_snapshot
from android_m03_python_overlay import build as build_overlay
from stage_android_m03_supervised import build as stage_probe
from windows_boot import DONOR

UPSTREAM = "https://github.com/HazyCrazy/Pokemon-Decades.git"
INDEX_SHA = "e2d53858282a6177e4d7ac7819a0f29a71aef35e815746eb3abe711927c4a2e6"
MAP_SHA = "dd63b48e1dca65d0c571b7f5d1ebbcd3284e40d9bae7781eab96d3019d0e533e"
LABEL = "blue-mapid-m03-source-qa-v1"
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)

def need(value, message):
    if not value:
        raise ValueError(message)

def plain(path):
    return (not path.is_symlink() and path.is_file() and
            not (getattr(path.lstat(), "st_file_attributes", 0) & REPARSE))

def sha(path):
    need(plain(path), f"expected plain file: {path.name}")
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()

def git(path, *args):
    return subprocess.check_output(
        ["git", "-C", str(path), "-c", "core.autocrlf=false", *args]
    ).decode("utf-8").strip()

def fetch(work, donor):
    donor.mkdir()
    git(donor, "init", "-q")
    git(donor, "remote", "add", "origin", UPSTREAM)
    git(donor, "config", "remote.origin.promisor", "true")
    git(donor, "config", "remote.origin.partialclonefilter", "blob:none")
    git(donor, "sparse-checkout", "set", "--cone", "Data", "Graphics", "Audio", "Fonts", "PBS")
    git(donor, "fetch", "--quiet", "--depth=1", "--no-tags", "--filter=blob:none", UPSTREAM, DONOR)
    git(donor, "checkout", "--quiet", "--detach", "FETCH_HEAD")
    need(git(donor, "rev-parse", "HEAD") == DONOR and not git(donor, "status", "--porcelain"),
         "source checkout is not clean and pinned")

def verify(work, descriptor):
    need(descriptor.get("label") == LABEL and descriptor.get("source_revision") == DONOR,
         "wrong or older QA recipe")
    nonce = descriptor.get("nonce")
    need(isinstance(nonce, str) and re.fullmatch(r"[a-f0-9]{24}", nonce), "invalid profile token")
    stage = work / "m03-workbench-source"
    root = stage / f"BlueMapIDM03-{nonce}"
    need(root.is_dir() and root.resolve(strict=True) == root, "unsafe game root")
    manifest = stage / "manifest.json"
    need(sha(manifest) == descriptor.get("manifest_sha256"), "manifest changed")
    binding = json.loads(manifest.read_text(encoding="ascii"))
    need(binding.get("nonce") == nonce and binding.get("maps") == 7, "wrong map manifest")
    shared, files = shared_snapshot(root)
    need(shared == binding.get("shared") and files == binding.get("immutable_files"),
         "installed files differ from compiled manifest")
    need(sha(root / "Data/Scripts.rxdata") == binding.get("diagnostic_scripts_sha256"),
         "boot archive changed")
    need(sha(root / "Data/Map10000.rxdata") == MAP_SHA and sha(root / "Data/MapInfos.rxdata") == INDEX_SHA,
         "map differs from native pilot")
    for name in ("M03-Synthetic-Saves", "M03-Evidence", "Plugins"):
        folder = root / name
        need(folder.is_dir() and folder.resolve(strict=True) == folder and not any(folder.iterdir()),
             "diagnostic profile must stay isolated and empty")
    return root

def main(work):
    need(work.is_absolute() and work.is_dir() and work.resolve(strict=True) == work and
         work.name.startswith("m03-source-bootstrap-") and
         not (getattr(work.lstat(), "st_file_attributes", 0) & REPARSE),
         "create an empty, separate m03-source-bootstrap-* work directory first")
    receipt = work / "source-qa-receipt.json"
    if receipt.exists() or receipt.is_symlink():
        need(plain(receipt), "unexpected receipt path")
        root = verify(work, json.loads(receipt.read_text(encoding="ascii")))
        print(f"M03_BOOTSTRAP_NOOP git_invocations=0 gameplay_writes=0 root={root.name}")
        return
    need(not any(work.iterdir()), "refusing a nonempty work directory with no validated receipt")
    with (work / ".m03-bootstrap-lock").open("x"):
        donor = work / "blue-m03-donor"
        scratch = work / "blue-m03-stage"
        target = scratch / "blue-mapid-m03-overlay-python"
        stage = work / "m03-workbench-source"
        scratch.mkdir()
        stage.mkdir()
        fetch(work, donor)
        build_overlay(donor, target, scratch)
        nonce = secrets.token_hex(12)
        stage_probe(stage, donor, target, nonce, host_ruby=False)
        info = {"label": LABEL, "source_revision": DONOR, "nonce": nonce,
                "manifest_sha256": sha(stage / "manifest.json")}
        root = verify(work, info)
        with receipt.open("x", encoding="ascii") as output:
            json.dump(info, output, sort_keys=True)
        print(f"M03_SOURCE_BOOTSTRAP_QA_OK maps=7 diagnostic=true launched=false root={root.name}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qa-work", type=Path, required=True)
    args = parser.parse_args()
    try:
        main(args.qa_work)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"MapID QA: {exc}\n")
