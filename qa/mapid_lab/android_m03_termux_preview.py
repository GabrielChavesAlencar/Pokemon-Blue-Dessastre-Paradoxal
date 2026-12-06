"""Unreleased source installer candidate for the separate Android MapID preview.

Git stays in Termux private storage. The game is verified and installed at a
fresh nonce-named path on shared storage. No app, stock game, or save is shipped.
"""
import ctypes
import errno
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from android_m03_normal_boot_contract import PREFIX
from android_m03_playable_candidate import LABEL, prepare, snapshot, verify
from android_m03_python_overlay import build as build_overlay
from android_m03_source_bootstrap import fetch, git, need, plain
from windows_boot import DONOR

PRIVATE = re.compile(r"/data/(?:data|user/[0-9]+|user_de/[0-9]+)/com\.termux/files/home")
SHARED = Path("/storage/emulated/0/Download")
RECIPE = "source-preview-termux-v1"

def canonical_dir(path):
    return path.is_absolute() and path.is_dir() and path.resolve(strict=True) == path and not path.is_symlink()

def promote_no_replace(source, dest):
    need(source.parent == dest.parent and canonical_dir(source) and canonical_dir(dest.parent),
         "staging and installation must share their parent")
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    need(rename is not None, "atomic no-replacement rename is unavailable; no game installed")
    rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(source), -100, os.fsencode(dest), 1):
        error = ctypes.get_errno()
        if error in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP):
            raise ValueError("shared storage does not support safe installation; no game installed")
        raise OSError(error, os.strerror(error), str(dest))

def state_write(path, state):
    with TemporaryDirectory(dir=path.parent, prefix=".receipt-") as tmp:
        proposal = Path(tmp) / "record"
        with proposal.open("x", encoding="ascii") as handle:
            json.dump(state, handle, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(proposal, path)

def name_of(record):
    tag = record.get("nonce")
    need(record.get("label") == LABEL and record.get("source") == DONOR and
         isinstance(tag, str) and re.fullmatch(r"[a-f0-9]{24}", tag) and
         isinstance(record.get("files"), dict), "invalid candidate installation receipt")
    return PREFIX+tag

def check_shared(path, record):
    need(canonical_dir(path) and path.name == name_of(record), "installation path is missing or linked")
    need(snapshot(path) == record["files"], "installed game differs from the verified manifest")
    return path

def stage_shared(shared, game, record):
    name = name_of(record)
    need(game.name == name and canonical_dir(game) and canonical_dir(shared),
         "source or shared root is not canonical")
    need(snapshot(game) == record["files"] and not any((game/"MapID-Preview-Saves").iterdir()),
         "candidate differs from source audit or contains a save")
    dest = shared/name
    if dest.exists() or dest.is_symlink():
        # Only interrupted, recorded delivery can revalidate one of our existing copies.
        return check_shared(dest, record)
    # Keep incoming files next to the final path. Fresh unpredictable names
    # mean interrupted/foreign staging directories are never opened or reused.
    with TemporaryDirectory(dir=shared, prefix="." + name + ".incoming-") as tmp:
        stage = Path(tmp)
        shutil.copytree(game, stage, dirs_exist_ok=True, symlinks=False)
        need(snapshot(stage) == record["files"], "destination staging does not match source hashes")
        promote_no_replace(stage, dest)
    return check_shared(dest, record)

def install(cache, shared):
    need(canonical_dir(cache) and canonical_dir(shared) and cache not in shared.parents and
         shared not in cache.parents and cache != shared, "cache and installation must stay separate")
    with (cache/"private.lock").open("a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        receipt = cache/"installation.json"
        pending = cache/"pending.json"
        bundle = cache/"owned-preview-candidate"
        def finish(record):
            target = shared/name_of(record)
            if target.exists() or target.is_symlink():
                root = check_shared(target, record)
            else:
                game = verify(bundle)
                need(json.loads((bundle/"candidate.json").read_text(encoding="ascii")) == record,
                     "recovery candidate manifest differs")
                root = stage_shared(shared, game, record)
            state_write(receipt, {"recipe":RECIPE,"manifest":record})
            pending.unlink()
            if bundle.exists():
                need(bundle.resolve(strict=True) == bundle and bundle.parent == cache,
                     "unexpected private cleanup path")
                shutil.rmtree(bundle)
            return root
        if receipt.exists() or receipt.is_symlink():
            need(plain(receipt), "invalid private receipt")
            data = json.loads(receipt.read_text(encoding="ascii"))
            need(data.get("recipe") == RECIPE, "unknown or incompatible installed recipe")
            record = data["manifest"]
            root = check_shared(shared/name_of(record), record)
            print(f"M03_TERMUX_PREVIEW_NOOP git_invocations=0 writes=0 root={root.name}")
            return root
        if pending.exists() or pending.is_symlink():
            need(plain(pending), "invalid pending receipt")
            record = json.loads(pending.read_text(encoding="ascii"))
            root = finish(record)
            print(f"M03_TERMUX_PREVIEW_RECOVERED git_invocations=0 root={root.name}")
            return root
        donor, scratch = cache/"blue-m03-donor", cache/"blue-m03-stage"
        if donor.exists() or donor.is_symlink():
            need(canonical_dir(donor) and git(donor, "rev-parse", "HEAD") == DONOR and
                 not git(donor, "status", "--porcelain"), "private source cache differs")
            need(git(donor, "remote", "get-url", "origin") == "https://github.com/HazyCrazy/Pokemon-Decades.git",
                 "private donor origin differs")
        else:
            fetch(cache, donor)
        scratch.mkdir(exist_ok=True)
        need(canonical_dir(scratch), "private stage is linked")
        overlay = scratch/"blue-mapid-m03-overlay-python"
        if not overlay.exists():
            build_overlay(donor, overlay, scratch)
        need(canonical_dir(overlay), "cached overlay is linked")
        need(not bundle.exists() and not bundle.is_symlink(), "unrecorded private stage is not used")
        prepare(donor, overlay, bundle, host_ruby=False)
        verify(bundle)
        record = json.loads((bundle/"candidate.json").read_text(encoding="ascii"))
        state_write(pending, record)
        root = finish(record)
        print(f"M03_TERMUX_PREVIEW_SOURCE_INSTALLED ruby_required=false release=false root={root.name}")
        return root

if __name__ == "__main__":
    home = Path.home().resolve(strict=True)
    need(PRIVATE.fullmatch(home.as_posix()) and canonical_dir(SHARED),
         "run in Termux with its private home and accessible shared Download folder")
    cache = home/".blue-mapid-android-preview-v1"
    cache.mkdir(mode=0o700, exist_ok=True)
    install(cache, SHARED)
