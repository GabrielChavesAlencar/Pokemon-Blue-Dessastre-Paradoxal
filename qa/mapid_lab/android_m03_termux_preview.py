"""Unreleased source installer candidate for the separate Android MapID preview.

Git stays in Termux private storage. The game is verified and installed at a
fresh nonce-named path on shared storage. No app, stock game, or save is shipped.
"""
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import shutil
from tempfile import TemporaryDirectory

from android_m03_normal_boot_contract import PREFIX
from android_m03_playable_candidate import LABEL, prepare, snapshot, verify
from android_m03_python_overlay import build as build_overlay
from android_m03_source_bootstrap import fetch, git, need, plain, sha
from windows_boot import DONOR

PRIVATE = re.compile(r"/data/(?:data|user/[0-9]+|user_de/[0-9]+)/com\.termux/files/home")
SHARED = Path("/storage/emulated/0/Download")
RECIPE = "source-preview-termux-v2"
OWNER = "mapid-preview-owner"
INCOMING = ".mapid-preview-incoming"

def canonical_dir(path):
    return path.is_absolute() and path.is_dir() and path.resolve(strict=True) == path and not path.is_symlink()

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

def journal_state(journal, transfer):
    if not journal.exists() and not journal.is_symlink():
        return None
    need(plain(journal), "invalid owned copy journal")
    state = json.loads(journal.read_text(encoding="ascii"))
    need(state.get("transfer") == transfer and isinstance(state.get("key"), str),
         "copy journal belongs to another transfer")
    return state

def copy_or_resume_file(src, target, key, expected, journal, transfer):
    # A private journal records the exact inode created exclusively by us,
    # before the first byte. Only that inode can ever be reopened to append.
    state = journal_state(journal, transfer)
    if state is None:
        with target.open("xb") as handle:
            st = os.fstat(handle.fileno())
            state_write(journal, {"transfer":transfer, "key":key, "device":st.st_dev, "inode":st.st_ino})
    else:
        need(state["key"] == key and plain(target), "unexpected interrupted shared file")
    state = journal_state(journal, transfer)
    fd = os.open(target, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "r+b") as handle, src.open("rb") as source:
        st = os.fstat(handle.fileno())
        need(st.st_nlink == 1 and (st.st_dev, st.st_ino) == (state.get("device"), state.get("inode")) and
             st.st_size <= src.stat().st_size, "interrupted file was replaced or enlarged")
        remaining = st.st_size
        while remaining:
            amount = min(remaining, 1024 * 1024)
            part = handle.read(amount)
            need(len(part) == amount and part == source.read(amount),
                 "interrupted file is not an exact source prefix")
            remaining -= amount
        handle.seek(st.st_size)
        shutil.copyfileobj(source, handle)
        handle.flush()
        os.fsync(handle.fileno())
    need(sha(target) == expected, "a copied file failed verification")
    journal.unlink()

def stage_shared(shared, game, record, transfer, journal):
    name = name_of(record)
    need(re.fullmatch(r"[a-f0-9]{48}", transfer) and game.name == name and
         canonical_dir(game) and canonical_dir(shared), "source or shared root is not canonical")
    need(snapshot(game) == record["files"] and not any((game/"MapID-Preview-Saves").iterdir()),
         "candidate differs from source audit or contains a save")
    dest = shared/name
    handoff = dest/INCOMING
    if not dest.exists() and not dest.is_symlink():
        # mkdir and all file writes are exclusive. No rename flags are needed
        # on emulated shared storage, and no foreign file can be overwritten.
        dest.mkdir()
        with handoff.open("x", encoding="ascii") as out:
            out.write(transfer)
    need(canonical_dir(dest) and plain(handoff) and handoff.read_text(encoding="ascii") == transfer,
         "shared destination is not the owned pending transfer")
    expected = record["files"]
    def verify_partial(current):
        found = snapshot(current)
        state = journal_state(journal, transfer)
        active = state["key"] if state else None
        need(active is None or active in expected, "journal names a non-manifest file")
        need(found.pop(INCOMING, None) == sha(handoff) and
             all((key == active or expected.get(key) == value) and key in expected
                 for key, value in found.items()),
             "existing destination data differs; no files were replaced")
        return found
    save = dest/"MapID-Preview-Saves"
    save.mkdir(exist_ok=True)
    need(canonical_dir(save) and not any(save.iterdir()), "pending installation unexpectedly contains saves")
    plugins = dest/"Plugins"
    plugins.mkdir(exist_ok=True)
    need(canonical_dir(plugins) and not any(plugins.iterdir()), "unexpected plugins in pending installation")
    found = verify_partial(dest)
    active = journal_state(journal, transfer)
    if active:
        key = active["key"]
        original, target = game/key, dest/key
        need(original.resolve(strict=True) == original and target.resolve() == target,
             "interrupted transfer path is not local")
        copy_or_resume_file(original, target, key, expected[key], journal, transfer)
        found = verify_partial(dest)
    for key in sorted(set(expected) - {OWNER} - set(found)):
        src, out_path = game/key, dest/key
        need(src.resolve(strict=True) == src and out_path.resolve() == out_path,
             "transfer path is not local")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        need(out_path.parent.resolve(strict=True) == out_path.parent, "transfer parent is linked")
        copy_or_resume_file(src, out_path, key, expected[key], journal, transfer)
    found = verify_partial(dest)
    need(set(found) >= set(expected) - {OWNER}, "staging incomplete")
    if OWNER not in found:
        # The in-game guard requires this exact receipt, so the install is not
        # allowed to launch until every other file has been verified.
        copy_or_resume_file(game/OWNER, dest/OWNER, OWNER, expected[OWNER], journal, transfer)
    need(verify_partial(dest) == expected, "files differ after activation marker")
    handoff.unlink()
    return check_shared(dest, record)

def install(cache, shared):
    need(canonical_dir(cache) and canonical_dir(shared) and cache not in shared.parents and
         shared not in cache.parents and cache != shared, "cache and installation must stay separate")
    with (cache/"private.lock").open("a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        receipt = cache/"installation.json"
        pending = cache/"pending.json"
        bundle = cache/"owned-preview-candidate"
        def finish(record, transfer):
            target = shared/name_of(record)
            marker = target/INCOMING
            if (target.exists() or target.is_symlink()) and not marker.exists() and not marker.is_symlink():
                root = check_shared(target, record)
            else:
                game = verify(bundle)
                need(json.loads((bundle/"candidate.json").read_text(encoding="ascii")) == record,
                     "recovery candidate manifest differs")
                root = stage_shared(shared, game, record, transfer, cache/"current-file.json")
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
            data = json.loads(pending.read_text(encoding="ascii"))
            root = finish(data["manifest"], data["transfer"])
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
        transfer = secrets.token_hex(24)
        state_write(pending, {"manifest":record,"transfer":transfer})
        root = finish(record, transfer)
        print(f"M03_TERMUX_PREVIEW_SOURCE_INSTALLED ruby_required=false release=false root={root.name}")
        return root

if __name__ == "__main__":
    home = Path.home().resolve(strict=True)
    need(PRIVATE.fullmatch(home.as_posix()) and canonical_dir(SHARED),
         "run in Termux with its private home and accessible shared Download folder")
    cache = home/".blue-mapid-android-preview-v1"
    cache.mkdir(mode=0o700, exist_ok=True)
    install(cache, SHARED)
