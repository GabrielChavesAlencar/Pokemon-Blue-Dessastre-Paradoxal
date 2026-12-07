"""Fixed-path retry transitions for the authenticated SOS repair."""
import os

from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF,parent,sync_dir
from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE,CACHE,ENGINE_REQUEST,MAX_RUBY,OWNER,REQUEST,STAGE,require
from qa.mapid_lab.android_integrated_no_json_upgrade import pending_steps
from qa.mapid_lab.android_integrated_no_json_upgrade_io import install,make,probe_shared,read_equal
from qa.mapid_lab.android_joiplay_controller_retry_io import large_existing
from qa.mapid_lab.android_joiplay_sos_retry_plan import LOG,MAX_LOG
from qa.mapid_lab.android_joiplay_sos_native_merge import OBSERVED
from qa.mapid_lab.android_joiplay_sos_removed_dat import EXPECTED
from qa.mapid_lab.android_integrated_compile_receipt import record
PBS=frozenset(OBSERVED)

BEFORE=(("public",REQUEST),("private",ARCHIVE),("private",OWNER),("public",ARCHIVE),("public",OWNER))
AFTER=(("public",CACHE),("public",STAGE),("public",LOG),("public",HANDOFF),("journal","state.json"),
       ("public",ENGINE_REQUEST),("public",REQUEST))
MAX_PBS=8_000_000


def limit(path):
    if path in PBS:
        return MAX_PBS
    if path==LOG:
        return MAX_LOG
    if path in (ARCHIVE,CACHE) or path in EXPECTED:
        return MAX_RUBY
    return 32768


def replace_pbs(here,leaf,op,*,shared):
    require(op.path in PBS and type(op.before) is bytes and type(op.after) is bytes and
            0<len(op.before)<=MAX_PBS and 0<len(op.after)<=MAX_PBS and op.before!=op.after,
            "unexpected SOS update")
    observed=read_equal(here,leaf,MAX_PBS)
    require(observed[0]==op.before and observed[1] is not None,"SOS input changed during recovery")
    temp=make(here,op.after)
    try:
        require(read_equal(here,leaf,MAX_PBS)==observed,"SOS source identity changed before replace")
        os.replace(temp,leaf,src_dir_fd=here,dst_dir_fd=here)
        sync_dir(here,shared=shared)
    finally:
        try:
            os.unlink(temp,dir_fd=here)
        except FileNotFoundError:
            pass
    require(read_equal(here,leaf,MAX_PBS)[0]==op.after,"SOS restoration failed readback")


def apply_retry(fds,steps,*,durable_check,before_resume,checkpoint=None,expected_dats=EXPECTED):
    require(bool(expected_dats) and expected_dats.keys()<=EXPECTED.keys(),"unexpected generated DAT set")
    dat_steps=steps[-2-len(expected_dats):-2]
    require(tuple((loc,op.path) for loc,op in dat_steps)==tuple(("public",p) for p in sorted(expected_dats)) and
            all(op.before is None and type(op.after) is bytes and record(op.after)==expected_dats[op.path]
                for _loc,op in dat_steps),"generated DAT must be missing and its private preimage exact")
    core=steps[:-2-len(expected_dats)]+steps[-2:]
    shape=tuple((loc,op.path) for loc,op in core)
    middle=shape[len(BEFORE):-len(AFTER)]
    required=tuple(("private",p) for p in sorted(PBS))
    lossy=tuple(path for loc,path in middle[len(required):] if loc=="public" and path in PBS)
    require(set(fds)=={"private","public","journal"} and
            len({(os.fstat(fd).st_dev,os.fstat(fd).st_ino) for fd in fds.values()})==3 and
            shape[:len(BEFORE)]==BEFORE and shape[-len(AFTER):]==AFTER and
            middle[:len(required)]==required and len(lossy)+len(required)==len(middle) and lossy==tuple(sorted(set(lossy))) and "PBS/pokemon.txt" in lossy and
            steps[0][1].after is None and steps[-1][1].before is None,
            "unexpected SOS retry steps or directory aliases")
    durable_check()
    observed={}
    for loc,op in steps:
        key=(loc,op.path)
        if key not in observed:
            with parent(fds[loc],op.path) as (here,leaf):
                observed[key]=read_equal(here,leaf,limit(op.path))[0]
    todo=pending_steps(steps,observed)
    if not todo:
        before_resume()
        return False
    with parent(fds["public"],REQUEST) as (here,_):
        probe_shared(here)
    for loc,op in todo:
        if loc=="public" and op.path==REQUEST and op.before is None:
            before_resume()
        with parent(fds[loc],op.path) as (here,leaf):
            if op.path in expected_dats:
                require(read_equal(here,leaf,limit(op.path))[0] is None,"removed DAT path was repopulated")
                temp=make(here,op.after)
                try:
                    require(read_equal(here,leaf,limit(op.path))[0] is None,"removed DAT appeared during retry")
                    os.rename(temp,leaf,src_dir_fd=here,dst_dir_fd=here)
                    sync_dir(here,shared=True)
                finally:
                    try:
                        os.unlink(temp,dir_fd=here)
                    except FileNotFoundError:
                        pass
                require(read_equal(here,leaf,limit(op.path))[0]==op.after,"restored DAT failed readback")
            elif op.path in PBS:
                replace_pbs(here,leaf,op,shared=loc=="public")
            elif op.path in (CACHE,LOG):
                large_existing(here,leaf,op)
            else:
                install(here,leaf,op,shared=loc=="public")
        if checkpoint:
            checkpoint(loc,op.path)
    return True
