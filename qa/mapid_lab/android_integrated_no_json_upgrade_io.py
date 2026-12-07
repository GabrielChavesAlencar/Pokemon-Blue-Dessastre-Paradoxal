"""Fixed-path byte transition adapter for a previously validated recovery plan.

The caller owns locked, canonical fds and persists the original plan before
invoking this adapter. No fallback uses truncate, a destructive recopy, or
external paths. Never call this without the launcher stopped.
"""
import os
from secrets import token_hex
import stat

from qa.mapid_lab.android_integrated_compile_handoff import parent, sync_dir
from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE, MAX_RUBY, OWNER, REQUEST, require
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
from qa.mapid_lab.android_integrated_no_json_upgrade import pending_steps

PATHS = {"private": {ARCHIVE, OWNER}, "public": {REQUEST, ARCHIVE, OWNER, HANDOFF},
         "journal": {"state.json"}}
RD = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
WR = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW


def identity(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_nlink, stat.S_IFMT(st.st_mode)


def scan(here, name, limit):
    try:
        fd = os.open(name, RD, dir_fd=here)
    except FileNotFoundError:
        return None, None
    with os.fdopen(fd, "rb") as inp:
        st = os.fstat(inp.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= limit,
                "recovery input is not an owned bounded single file")
        baseline = identity(st)
        value = inp.read(limit+1)
        require(len(value) == st.st_size and
                identity(os.fstat(inp.fileno())) == baseline ==
                identity(os.stat(name,dir_fd=here,follow_symlinks=False)), "recovery file changed during read")
        return value, baseline


def read_equal(here, name, limit):
    a = scan(here,name,limit)
    require(a == scan(here,name,limit), "recovery file is unstable")
    return a


def make(here, blob):
    name = ".blue-mapid-upgrade-" + token_hex(16)
    fd = os.open(name,WR,0o600,dir_fd=here)
    try:
        with os.fdopen(fd,"wb") as out:
            out.write(blob)
            out.flush()
            os.fsync(out.fileno())
        require(read_equal(here,name,len(blob))[0] == blob, "staged recovery bytes differ")
    except BaseException:
        os.unlink(name,dir_fd=here)
        raise
    return name


def probe_shared(here):
    """Require regular-file atomic overwrite before ever modifying an owned input."""
    a = b = None
    try:
        a = make(here,b"blue-old")
        b = make(here,b"blue-new")
        os.replace(b,a,src_dir_fd=here,dst_dir_fd=here)
        b = None
        sync_dir(here,shared=True)
        require(read_equal(here,a,32)[0] == b"blue-new", "Android file replace failed readback")
    finally:
        for name in (a,b):
            if name is not None:
                try:
                    os.unlink(name,dir_fd=here)
                except FileNotFoundError:
                    pass
        sync_dir(here,shared=True)


def install(here, leaf, op, *, shared):
    limit = MAX_RUBY if op.path == ARCHIVE else 32768
    before = read_equal(here,leaf,limit)
    require(before[0] == op.before, "recovery input is not at the recorded state: "+op.path)
    if op.after is None:
        require(read_equal(here,leaf,limit) == before and before[1] is not None,
                "launch-request ownership changed")
        os.unlink(leaf,dir_fd=here)
    else:
        tmp = make(here, op.after)
        try:
            require(read_equal(here,leaf,limit) == before, "recovery bytes changed before replacement")
            if op.before is None:
                # Restore the final request via an ordinary same-directory rename.
                # The stopped runtime and single transfer lease are required.
                os.rename(tmp,leaf,src_dir_fd=here,dst_dir_fd=here)
            else:
                os.replace(tmp,leaf,src_dir_fd=here,dst_dir_fd=here)
        finally:
            try:
                os.unlink(tmp,dir_fd=here)
            except FileNotFoundError:
                pass
    sync_dir(here,shared=shared)
    require(read_equal(here,leaf,limit)[0] == op.after, "updated recovery file failed readback")


def apply(fds, steps, *, before_resume=None, checkpoint=None):
    """Apply verified changes after a successful shared-file filesystem probe.

    before_resume is the caller's full candidate-source and identity recheck;
    it must raise on mismatch, before the guard is re-enabled.
    """
    expected_order = (("public",REQUEST),("private",ARCHIVE),("private",OWNER),
                      ("public",ARCHIVE),("public",OWNER),("public",HANDOFF),
                      ("journal","state.json"),("public",REQUEST))
    require(set(fds) == set(PATHS) and tuple((loc,op.path) for loc,op in steps) == expected_order and
            steps[0][1].after is None and steps[-1][1].before is None and before_resume is not None,
            "recovery requires three locked scopes and final full verification")
    require(len({(os.fstat(fd).st_dev,os.fstat(fd).st_ino) for fd in fds.values()}) == 3,
            "recovery scope directory alias")
    observed = {}
    for location,op in steps:
        require(location in PATHS and op.path in PATHS[location], "unexpected recovery path")
        key = (location,op.path)
        if key in observed:
            continue
        limit = MAX_RUBY if op.path==ARCHIVE else 32768
        with parent(fds[location],op.path) as (here,leaf):
            observed[key] = read_equal(here,leaf,limit)[0]
    todo = pending_steps(steps,observed)
    if not todo:
        before_resume()
        return
    with parent(fds["public"],REQUEST) as (here,_):
        probe_shared(here)
    for location,op in todo:
        if location=="public" and op.path==REQUEST and op.before is None:
            before_resume()
        with parent(fds[location],op.path) as (here,leaf):
            install(here,leaf,op,shared=(location=="public"))
        if checkpoint:
            checkpoint(location,op.path)
