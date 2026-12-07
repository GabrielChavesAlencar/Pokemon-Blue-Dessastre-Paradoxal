"""Plan an exact stopped-compiler retry after the observed Set Controls error.

The caller must independently obtain these bytes from owner-bound private and
public directories. This planner has no filesystem operations.
"""
import re

from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF, verify_inventory
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, CACHE, ENGINE_REQUEST, ERROR, MAX_RUBY, OWNER, OUTPUT, RECEIPT, REQUEST, STAGE,
    canonical_json, record, require, validate_cache, validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement, UpgradePlan, handoff
from qa.mapid_lab.android_joiplay_controller_compat import patch_archive

LOG="errorlog.txt"
MAX_LOG=128_000
REQUIRED_CURRENT={CACHE, ENGINE_REQUEST, ERROR, LOG, OUTPUT, RECEIPT, REQUEST, STAGE}


def exact_axes_failure(log):
    require(type(log) is bytes and 0<len(log)<=MAX_LOG,"expected bounded Set Controls diagnostic")
    lines=log.decode("utf-8","replace").splitlines()
    header=[i for i,line in enumerate(lines) if re.fullmatch(r"\[20\d\d-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4}\]",line)]
    require(bool(header),"no dated JoiPlay error")
    last=lines[header[-1]+1:]
    exact=[
        "Exception: NoMethodError",
        "Message: undefined method `axes_left' for Input::Controller:Module",
        "[Set Controls] Script.rb:312:in `axis_state'",
        "[Set Controls] Script.rb:297:in `block in refresh_axis_array'",
    ]
    cursor=0
    for item in exact:
        require(item in last[cursor:],"last JoiPlay error is not the exact Set Controls failure")
        cursor=last.index(item,cursor)+1
    require(any(re.fullmatch(r"Compiler:1080:in `main'",line) for line in last[cursor:]),
            "Set Controls error did not originate in the compiler")


def plan(source, anchored, journal, private_cache, engine, current, binding_sources):
    """Return immutable operations; retain interrupted compiler evidence privately first."""
    old=anchored.owner
    validate_owner(source,old)
    require(old["schema"]==2,"retry requires the existing v2 Android workshop")
    verify_inventory(source,old,anchored.files)
    require(type(journal) is dict and journal.get("inventory")==anchored.inventory_sha256 and
            journal.get("current") is None and journal.get("next")==len(anchored.files),
            "anchored transfer is not complete")
    require(type(current) is dict and current.keys()==REQUIRED_CURRENT and
            all(current[path] is None for path in (ERROR,OUTPUT,RECEIPT,ENGINE_REQUEST)) and
            current[STAGE]==b"compiler","retry needs a stopped compiler before any final output")
    exact_axes_failure(current[LOG])
    boot=(old["nonce"]+","+old["scope_digest"]).encode("ascii")
    require(current[REQUEST]==boot and record(boot)==anchored.files[REQUEST],
            "old integrated compile trigger differs")
    expected_cache=old["before_outputs"][CACHE]
    if expected_cache is None:
        require(private_cache is None and CACHE not in anchored.files,"unexpected private plugin-cache preimage")
    else:
        require(type(private_cache) is bytes and 0<len(private_cache)<=MAX_RUBY and
                record(private_cache)==anchored.files.get(CACHE)==expected_cache,
                "private plugin cache does not match its preimage")
    require(type(engine) is bytes and len(engine)<=128 and record(engine)==anchored.files[ENGINE_REQUEST],
            "private engine trigger does not match original transport")
    interrupted=current[CACHE]
    require(type(interrupted) is bytes and 0<len(interrupted)<=MAX_RUBY and interrupted!=private_cache,
            "missing exact interrupted or modified plugin cache")
    bindings=source["plugin_bindings"]
    require(binding_sources.keys()==bindings.keys() and
            all(record(binding_sources[k])==source["files"][info["source"]] for k,info in bindings.items()),
            "compiled-plugin source witness changed")
    try:
        validate_cache(interrupted,bindings,binding_sources)
    except (ValueError,TypeError,IndexError,EOFError) as exc:
        raise ValueError("interrupted plugin cache does not match owned sources") from exc
    old_script=anchored.replacements[0].after
    require(record(old_script)==old["compiler"],"anchored compiler preimage changed")
    new_script=patch_archive(old_script)
    require(new_script!=old_script,"analog compatibility is already present")
    owner=dict(old,compiler=record(new_script))
    validate_compiler_archive(new_script,owner)
    files=dict(anchored.files)
    files.update({ARCHIVE:owner["compiler"],OWNER:record(canonical_json(owner))})
    verify_inventory(source,owner,files)
    upgrade=UpgradePlan(owner,files,record(canonical_json(files))["sha256"],(
        Replacement(ARCHIVE,old_script,new_script),
        Replacement(OWNER,canonical_json(old),canonical_json(owner)),
        Replacement(HANDOFF,handoff(old,anchored.files),handoff(owner,files)),
    ))
    archive,owner_op,marker=upgrade.replacements
    # log evidence must already be durable in Termux-private storage. Only the
    # exact preimages are retired; the old finished no-JSON and cwd records stay.
    return upgrade,(
        ("public",Replacement(REQUEST,boot,None)),
        ("private",archive),("private",owner_op),
        ("public",archive),("public",owner_op),
        ("public",Replacement(CACHE,interrupted,private_cache)),
        ("public",Replacement(STAGE,b"compiler",None)),
        ("public",Replacement(LOG,current[LOG],None)),
        ("public",marker),
        ("journal",Replacement("state.json",canonical_json(journal),
                               canonical_json(dict(journal,inventory=upgrade.inventory_sha256)))),
        ("public",Replacement(ENGINE_REQUEST,None,engine)),
        ("public",Replacement(REQUEST,None,boot)),
    )
