"""Seed the frozen IB02 rules cache with an already acquired exact original.

For a disposable Linux GitHub runner only. No acquisition, extraction, marker,
or publication happens here. Frozen restore.py independently checks the digest.
"""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import shutil
import stat
import subprocess


GEN9_SHA256 = "1a12e96a48f790ac082b06e119c3422b00e7a12e59d5de218a02d67331881e85"
RESTORE_BLOB = "91724f6097fd350ef2338e123400f2311f50b6e0"
ARCHIVE = "gen9-v3.3.3.rar"
ARCHIVE_BYTES = 56_750_233
RAR_MAGIC = (b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact_dir(p):
    require(p.is_absolute() and p.resolve(strict=True) == p and p.is_dir() and
            not p.is_symlink(), "expected an owned, unredirected QA directory")


def stage_cache(recipe, bench):
    exact_dir(recipe)
    exact_dir(bench)
    originals = bench / "verified-inputs"
    try:
        exact_dir(originals)
    except FileNotFoundError as exc:
        raise ValueError("verified Gen9 handoff is absent; leave IB02 dormant") from exc
    src = originals / ARCHIVE

    work = recipe / ".blue-work"
    require(not os.path.lexists(work), "frozen checkout cache is not clean")
    target = work / "official-rules"
    final = target / ARCHIVE
    temp = target / (ARCHIVE + ".part")
    try:
        # O_NONBLOCK rejects FIFOs promptly after fstat; no following symbolic links.
        fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as exc:
        raise ValueError("verified Gen9 handoff is absent or redirected") from exc
    with os.fdopen(fd, "rb") as original:
        attrs = os.fstat(original.fileno())
        require(stat.S_ISREG(attrs.st_mode) and attrs.st_nlink == 1 and
                attrs.st_size == ARCHIVE_BYTES, "invalid Gen9 input type or byte count")
        require(original.read(8).startswith(RAR_MAGIC), "Gen9 input is not a RAR archive")
        original.seek(0)
        work.mkdir(mode=0o700)
        try:
            target.mkdir(mode=0o700)
            digest = sha256()
            count = 0
            with temp.open("xb") as output:
                for data in iter(lambda: original.read(1024 * 1024), b""):
                    count += len(data)
                    require(count <= attrs.st_size, "Gen9 input changed while staging")
                    digest.update(data)
                    output.write(data)
            after = os.fstat(original.fileno())
            same = lambda a: (a.st_dev, a.st_ino, a.st_mode, a.st_nlink, a.st_size,
                              a.st_mtime_ns, a.st_ctime_ns)
            require(same(attrs) == same(after) == same(src.lstat()) and count == attrs.st_size,
                    "Gen9 input changed while staging")
            require(digest.hexdigest() == GEN9_SHA256, "Gen9 input SHA-256 mismatch")
            # Newly owned directory; the final name did not exist before validation.
            temp.rename(final)
        except BaseException:
            temp.unlink(missing_ok=True)
            if target.is_dir():
                target.rmdir()
            work.rmdir()
            raise
    return final


@contextmanager
def bsd_tar_for_frozen_restore(bench):
    exact_dir(bench)
    command = shutil.which("bsdtar")
    require(command is not None, "install libarchive-tools before frozen Linux source capture")
    bsdtar = Path(command).resolve(strict=True)
    version = subprocess.run([str(bsdtar), "--version"], text=True, capture_output=True,
                             check=True, timeout=10).stdout
    require(version.startswith("bsdtar ") and "libarchive" in version,
            "frozen restore requires libarchive bsdtar")
    bin_ = bench / "frozen-restore-bin"
    bin_.mkdir(mode=0o700)
    old_path = os.environ.get("PATH")
    try:
        (bin_ / "tar").symlink_to(bsdtar)
        os.environ["PATH"] = os.pathsep.join((str(bin_), old_path or os.defpath))
        require(shutil.which("tar") == str(bin_ / "tar"), "failed to scope tar to frozen install")
        yield
    finally:
        if old_path is None:
            os.environ.pop("PATH", None)
        else:
            os.environ["PATH"] = old_path
        (bin_ / "tar").unlink(missing_ok=True)
        bin_.rmdir()
