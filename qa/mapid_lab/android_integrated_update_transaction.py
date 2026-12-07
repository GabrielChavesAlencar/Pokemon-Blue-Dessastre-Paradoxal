"""Disposable Linux prototype for the integrated Android MapID delta.

Only declared asset paths are opened. The caller must present an authenticated
target manifest and content streams. Private state and the installed game stay
separate. The in-place transaction requires a closed game and no other writer.
This has not been validated on Android shared storage.
"""
from contextlib import contextmanager
import ctypes
import errno
import fcntl
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import sys
import uuid

from qa.mapid_lab.android_integrated_update_identity import (
    STABLE_DIR, canonical_path, identity, need, plan, validate,
)

_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
_READ = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC
_WRITE = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
_RECEIPT = "version.json"
_JOURNAL = "journal.json"
_BLOCK_SIZE = 1024 * 1024


@contextmanager
def _directory(absolute):
    need(absolute.is_absolute() and ".." not in absolute.parts, "unsafe anchor")
    fd = os.open("/", _DIR)
    try:
        for part in absolute.parts[1:]:
            child = os.open(part, _DIR, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _parent(anchor, relative, create=False):
    parts = canonical_path(relative).split("/")
    fd = os.dup(anchor)
    try:
        for part in parts[:-1]:
            try:
                sibling = os.open(part, _DIR, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                try:
                    os.mkdir(part, mode=0o755, dir_fd=fd)
                    os.fsync(fd)
                except FileExistsError:
                    pass
                sibling = os.open(part, _DIR, dir_fd=fd)
            os.close(fd)
            fd = sibling
        yield fd, parts[-1]
    finally:
        os.close(fd)


def _stat_regular(fd):
    st = os.fstat(fd)
    need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "nonregular or aliased file refused")
    return st


@contextmanager
def _reader(anchor, name):
    fd = os.open(name, _READ, dir_fd=anchor)
    with os.fdopen(fd, "rb") as fp:
        _stat_regular(fp.fileno())
        yield fp


def _digest(fp):
    digest = sha256()
    size = 0
    while block := fp.read(_BLOCK_SIZE):
        digest.update(block)
        size += len(block)
    return {"size": size, "sha256": digest.hexdigest()}


def _inspect_at(anchor, name):
    try:
        with _reader(anchor, name) as fp:
            return _digest(fp)
    except FileNotFoundError:
        return None


def _inspect(root, rel):
    try:
        with _parent(root, rel) as (directory, name):
            return _inspect_at(directory, name)
    except FileNotFoundError:
        return None


def _json_at(anchor, name):
    try:
        with _reader(anchor, name) as fp:
            raw = fp.read(32 * _BLOCK_SIZE + 1)
    except FileNotFoundError:
        return None
    need(len(raw) <= 32 * _BLOCK_SIZE, "oversized private record")
    return json.loads(raw)


def _rename_new(anchor, temporary, name):
    # Linux only. A new managed file must not overwrite an unowned file.
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    need(rename is not None, "atomic no-replace rename requires Linux renameat2")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                       ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(anchor, os.fsencode(temporary), anchor, os.fsencode(name), 1) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), name)


def _write_atomic(anchor, name, source, expected, *, no_replace=False, executable=False,
                  before_commit=None):
    temporary = ".mapid-tmp-" + uuid.uuid4().hex
    fd = os.open(temporary, _WRITE, mode=0o700 if executable else 0o600, dir_fd=anchor)
    try:
        digest = sha256()
        size = 0
        with os.fdopen(fd, "wb") as out:
            while block := source.read(_BLOCK_SIZE):
                size += len(block)
                need(size <= expected["size"], "payload exceeded manifest size")
                digest.update(block)
                out.write(block)
            need(expected == {"size": size, "sha256": digest.hexdigest()}, "payload hash or size mismatch")
            out.flush()
            os.fsync(out.fileno())
        if before_commit:
            before_commit()
        if no_replace:
            _rename_new(anchor, temporary, name)
        else:
            os.replace(temporary, name, src_dir_fd=anchor, dst_dir_fd=anchor)
        os.fsync(anchor)
    finally:
        try:
            os.unlink(temporary, dir_fd=anchor)
        except FileNotFoundError:
            pass


def _write_json(anchor, name, obj, *, new=False):
    raw = (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()
    _write_atomic(anchor, name, io.BytesIO(raw),
                  {"size": len(raw), "sha256": sha256(raw).hexdigest()}, no_replace=new)


def _inode(fd):
    st = os.fstat(fd)
    return [st.st_dev, st.st_ino]


@contextmanager
def _locked(installation, private):
    installation, private = Path(installation), Path(private)
    need(sys.platform == "linux" and installation.name == STABLE_DIR,
         "wrong integrated installation")
    need(installation != private and not installation.is_relative_to(private)
         and not private.is_relative_to(installation), "private state must be separate")
    with _directory(installation) as root, _directory(private) as internal:
        status = os.fstat(internal)
        need(status.st_uid == os.getuid() and stat.S_IMODE(status.st_mode) == 0o700,
             "private state is not owner-only")
        lockfd = os.open("update.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC,
                         mode=0o600, dir_fd=internal)
        try:
            _stat_regular(lockfd)
            try:
                fcntl.flock(lockfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                if error.errno in (errno.EACCES, errno.EAGAIN):
                    raise ValueError("installation update is already locked") from error
                raise
            yield root, internal
        finally:
            os.close(lockfd)


def _version(root, manifest):
    return {"anchor": _inode(root), "build": identity(manifest), "manifest": manifest}


def _verify_preimage(root, files):
    return {name: _inspect(root, name) for name in files}


def provision_fixture(installation, private, manifest):
    """Write the very first version receipt for an already verified fixture."""
    files = validate(manifest)
    with _locked(installation, private) as (root, internal):
        need(_json_at(internal, _RECEIPT) is None and _json_at(internal, _JOURNAL) is None,
             "fixture already has state")
        need(_verify_preimage(root, files) == files, "fixture does not match its manifest")
        _write_json(internal, _RECEIPT, _version(root, manifest), new=True)


def _transaction_key(delta):
    return tuple((rel, "delta-" + delta["new"] + "-%06d" % (i + 1))
                 for i, rel in enumerate(delta["fetch"]))


def _unlink_at(directory, name):
    try:
        os.unlink(name, dir_fd=directory)
    except FileNotFoundError:
        return
    os.fsync(directory)


def _verify_progress(root, previous, target, delta):
    """Before any resume mutation, reject unexpected states anywhere owned."""
    allowed = set(delta["fetch"]) | set(delta["remove"])
    for path in previous.keys() | target.keys():
        seen = _inspect(root, path)
        if path in allowed:
            need(seen in (previous.get(path), target.get(path)), "unexpected intermediate asset: " + path)
        else:
            need(seen == previous[path], "unchanged asset differs: " + path)


def _verify_result(root, target, removed):
    need(_verify_preimage(root, target) == target, "target assets do not match")
    need(all(_inspect(root, rel) is None for rel in removed), "retired asset still exists")


def apply_update(installation, private, target, fetch, checkpoint=None):
    """Stage/verify changed content, apply or resume, commit the version last.

    fetch(rel) returns an owned binary context-managed stream for a requested
    changed asset. checkpoint is used only for QA fault injection.
    """
    current_target = validate(target)
    check = checkpoint or (lambda phase, name: None)
    with _locked(installation, private) as (root, internal):
        receipt = _json_at(internal, _RECEIPT)
        need(type(receipt) is dict and set(receipt) == {"anchor", "build", "manifest"} and
             receipt == _version(root, receipt["manifest"]),
             "invalid installed version receipt")
        journal = _json_at(internal, _JOURNAL)
        requested = identity(target)
        received = 0
        mutations = 0
        resumed = journal is not None
        if not resumed:
            prior = receipt["manifest"]
            previous = prior["files"]
            delta = plan(prior, target, _verify_preimage(root, previous))
            if delta["no_op"]:
                return {"build": delta["new"], "received": 0, "mutations": 0, "resumed": False, "no_op": True}
            need(all(_inspect(root, rel) is None for rel in delta["fetch"] if rel not in previous),
                 "new asset would overwrite an unowned file")
            stage = _transaction_key(delta)
            for name, blob in stage:
                expected = current_target[name]
                if _inspect_at(internal, blob) != expected:
                    with fetch(name) as source:
                        _write_atomic(internal, blob, source, expected)
                    received += expected["size"]
            need(_verify_preimage(root, previous) == previous and
                 all(_inspect(root, rel) is None for rel in delta["fetch"] if rel not in previous),
                 "preimage changed while staging")
            journal = {"anchor": _inode(root), "previous": prior, "target": requested}
            _write_json(internal, _JOURNAL, journal, new=True)
            check("prepared", "")
        else:
            need(type(journal) is dict and set(journal) == {"anchor", "previous", "target"} and
                 journal["anchor"] == _inode(root) and journal["target"] == requested,
                 "resume requires the exact requested edition and target")
            prior = journal["previous"]
            previous = validate(prior)
            delta = plan(prior, target, previous)
            stage = _transaction_key(delta)
            need(not delta["no_op"] and receipt["build"] in (delta["old"], delta["new"]),
                 "invalid interrupted transaction")
            if receipt["build"] == delta["new"]:
                _verify_result(root, current_target, delta["remove"])
                for _, blob in stage:
                    _unlink_at(internal, blob)
                _unlink_at(internal, _JOURNAL)
                return {"build": delta["new"], "received": 0, "mutations": 0, "resumed": True, "no_op": True}

        # Check the entire plan before the first mutation. Only declared files are opened.
        _verify_progress(root, previous, current_target, delta)
        need(all(_inspect_at(internal, blob) == current_target[rel] for rel, blob in stage),
             "verified staged asset missing or changed")
        for rel, blob in stage:
            expected = current_target[rel]
            if _inspect(root, rel) == expected:
                continue
            before = previous.get(rel)
            with _parent(root, rel, create=True) as (directory, leaf), _reader(internal, blob) as fp:
                need(_inspect_at(directory, leaf) == before, "asset changed before replacement")
                def match_preimage():
                    need(_inspect_at(directory, leaf) == before, "asset changed during replacement")
                _write_atomic(directory, leaf, fp, expected, no_replace=before is None,
                              executable=leaf.casefold() == "game.exe", before_commit=match_preimage)
            mutations += 1
            check("asset", rel)
        for rel in delta["remove"]:
            seen = _inspect(root, rel)
            if seen is None:
                continue
            with _parent(root, rel) as (directory, leaf):
                need(_inspect_at(directory, leaf) == previous[rel], "retired asset changed")
                _unlink_at(directory, leaf)
            mutations += 1
            check("retired", rel)
        _verify_result(root, current_target, delta["remove"])
        _write_json(internal, _RECEIPT, _version(root, target))
        check("committed", "")
        for _, blob in stage:
            _unlink_at(internal, blob)
        _unlink_at(internal, _JOURNAL)
        return {"build": delta["new"], "received": received, "mutations": mutations,
                "resumed": resumed, "no_op": False}
