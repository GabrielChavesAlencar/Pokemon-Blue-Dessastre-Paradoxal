"""Apply a fixed, owner-bound retry plan without recycling the full Android workshop."""
import os

from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF, parent, sync_dir
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, CACHE, ENGINE_REQUEST, MAX_RUBY, OWNER, REQUEST, STAGE, require,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import pending_steps
from qa.mapid_lab.android_integrated_no_json_upgrade_io import install, make, probe_shared, read_equal
from qa.mapid_lab.android_joiplay_controller_retry_plan import LOG, MAX_LOG
from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD, verify as verify_preload

ORDER=(
    ("public",REQUEST),("private",PRELOAD),("public",PRELOAD),("public",CACHE),("public",STAGE),
    ("public",LOG),("public",HANDOFF),("journal","state.json"),
    ("public",ENGINE_REQUEST),("public",REQUEST),
)


def limit(path):
    return MAX_RUBY if path in (ARCHIVE,CACHE) else MAX_LOG if path==LOG else 32768


def large_existing(here,leaf,op):
    """Only CACHE may be overwritten; only the retained cache/log may be retired."""
    require(op.path in (CACHE,LOG) and type(op.before) is bytes and
            (op.path==CACHE or op.after is None),"unexpected bulky retry operation")
    size=limit(op.path)
    observed=read_equal(here,leaf,size)
    require(observed[0]==op.before and observed[1] is not None,"retry evidence changed")
    tmp=None
    try:
        if op.after is None:
            require(read_equal(here,leaf,size)==observed,"retry evidence changed before retirement")
            os.unlink(leaf,dir_fd=here)
        else:
            tmp=make(here,op.after)
            require(read_equal(here,leaf,size)==observed,"retry cache changed before replacement")
            os.replace(tmp,leaf,src_dir_fd=here,dst_dir_fd=here)
            tmp=None
        sync_dir(here,shared=True)
        require(read_equal(here,leaf,size)[0]==op.after,"retry replacement failed readback")
    finally:
        if tmp:
            try:
                os.unlink(tmp,dir_fd=here)
            except FileNotFoundError:
                pass


def apply_retry(fds,steps,*,durable_check,before_resume,checkpoint=None):
    require(set(fds)=={"public","private","journal"} and
            len({(os.fstat(fd).st_dev,os.fstat(fd).st_ino) for fd in fds.values()})==3 and
            tuple((loc,op.path) for loc,op in steps) in (ORDER,ORDER[:1]+ORDER[2:]) and
            steps[0][1].after is None and steps[-1][1].before is None and
            callable(durable_check) and callable(before_resume),"retry must use the exact transfer and scopes")
    for loc,op in steps:
        if op.path==PRELOAD:
            require(op.before is None,"retry must not overwrite a preload")
            verify_preload(op.after)
    durable_check()
    observed={}
    for loc,op in steps:
        key=(loc,op.path)
        if key not in observed:
            with parent(fds[loc],op.path) as (here,leaf):
                observed[key]=read_equal(here,leaf,limit(op.path))[0]
    rest=pending_steps(steps,observed)
    if not rest:
        before_resume()
        return False
    with parent(fds["public"],REQUEST) as (here,_):
        probe_shared(here)
    for loc,op in rest:
        if loc=="public" and op.path==REQUEST and op.before is None:
            before_resume()
        with parent(fds[loc],op.path) as (here,leaf):
            if op.path in (CACHE,LOG):
                large_existing(here,leaf,op)
            else:
                install(here,leaf,op,shared=loc=="public")
        if checkpoint:
            checkpoint(loc,op.path)
    return True
