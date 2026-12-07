"""Detached proof of a possible shared-storage read-back rule.

Caller must know that this directory is the owned shared Download workshop
and that expected is the authenticated transport/output digest for this exact
file. Not for creating or measuring a private source manifest. The caller must pass an authenticated expected record;
a passing hosted test does not imply Android reproduction.
"""
from hashlib import sha256
import os
import re
import stat


READ = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
PHASES = frozenset(("public after copy", "public resume recheck", "public candidate readback"))
HEX = re.compile(r"[a-f0-9]{64}\Z")
CHUNK = 1024*1024
LIMIT = 256_000_000


def confirmed_shared_readback(directory_fd, leaf, relative, expected, *, phase):
    """Authenticate the exact opened bytes; only timestamp disagreement may retry.

    Even two identical hashes cannot excuse inode, type, nlink or size drift.
    A second independent read after timestamp drift is bounded to one extra
    complete read. Private/unattested reads remain under the original stricter
    timestamp rule and must not call this helper at all.
    """
    if phase not in PHASES:
        raise ValueError("read-back phase is not owned shared storage")
    if (type(leaf) is not str or leaf in ("",".","..") or "/" in leaf or "\\" in leaf or
        type(relative) is not str or relative.rsplit("/",1)[-1] != leaf or
        type(expected) is not dict or expected.keys() != {"size","sha256"} or
        type(expected["size"]) is not int or not 0 <= expected["size"] <= LIMIT or
        type(expected["sha256"]) is not str or not HEX.fullmatch(expected["sha256"])):
        raise ValueError("exact authenticated read-back record is required")

    def check(ok, why):
        if not ok:
            raise ValueError(phase + ": " + why + ": " + relative)

    def structural(st):
        check(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "file is indirect or no longer regular")
        check(st.st_size == expected["size"], "file size differs from the transport")
        return st.st_dev,st.st_ino,st.st_nlink,st.st_size

    def timestamps(st):
        return st.st_mtime_ns,st.st_ctime_ns

    retained = None
    saw_drift = False
    for attempt in (1,2):
        fd = os.open(leaf,READ,dir_fd=directory_fd)
        with os.fdopen(fd,"rb") as stream:
            before = os.fstat(stream.fileno())
            anchor = structural(before)
            check(retained in (None,anchor), "opened inode differs from first read")
            digest,size = sha256(),0
            while data := stream.read(CHUNK):
                size += len(data)
                check(size <= expected["size"], "file grew during read-back")
                digest.update(data)
            after = os.fstat(stream.fileno())
            named = os.stat(leaf,dir_fd=directory_fd,follow_symlinks=False)
            check(anchor == structural(after) == structural(named), "file identity changed during read-back")
            check(size == expected["size"] and digest.hexdigest() == expected["sha256"],
                  "content SHA-256 differs from the transport")
            drift = timestamps(before) != timestamps(after) or timestamps(after) != timestamps(named)
            saw_drift = saw_drift or drift
            if not drift or attempt == 2:
                return {"record": dict(expected), "timestamp_only_disagreement": saw_drift, "reads": attempt}
            retained = anchor
    raise AssertionError("bounded read-back loop ended without a result")
