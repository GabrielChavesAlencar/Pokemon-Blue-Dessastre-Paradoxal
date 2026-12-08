"""Recover only the known, complete yet unpublishable regional compilation."""
import json

from qa.mapid_lab.android_compiler_output_receipt import MAX_BYTES, MAX_TOTAL, PAIR, validate_contract
from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED, verify_output_family
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF, order, scope_bytes, verify_inventory
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, COUNTS, ENGINE_REQUEST, ERROR, OUTPUT, OWNER, RECEIPT, REQUEST,
    STAGE, canonical_json, record, require,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement, handoff
from qa.mapid_lab.android_joiplay_digest_retry_transaction import CONTROLS, MAPS, RESET
from qa.mapid_lab.android_native_regional_pbs import PATHS
from qa.mapid_lab.android_native_regional_pbs_archive import patch_regional_archive

OBSERVED_PARTIAL = {
    "Data/map_metadata.dat": dict(size=27253,sha256="10c947e33dd8fdbdad7bfb8cf717672c1a9cc619307cff4d9512a1df789c9a96"),
    "Data/map_connections.dat": dict(size=791,sha256="5751ccdd0f3755b91839be04750936ea24481ff7657b6da551b571c18798ac85"),
}


def approved_partial(owner, public, observed=OBSERVED_PARTIAL):
    token = scope_bytes(owner)
    require(public[STAGE]==b"geography" and public[ENGINE_REQUEST] is None and public[ERROR] is None and
            public[RECEIPT] == token+b","+b",".join(str(v).encode("ascii") for v in COUNTS),
            "workshop does not contain a complete stopped native receipt")
    raw = public[OUTPUT]
    require(type(raw) is bytes and 0 < len(raw) <= 8192, "output receipt is unavailable")
    checked = json.loads(raw)
    require(canonical_json(checked)==raw, "output receipt is not canonical")
    validate_contract(owner,checked)
    require(observed.keys()==OBSERVED_PARTIAL.keys(), "invalid partial build signature")
    for path, expected in observed.items():
        require(checked["files"].get(path)==expected, "not the observed partial regional build: "+path)
    for path in STATIC_AUDITED:
        current = public[path]
        require(type(current) is bytes and 2 <= len(current) <= MAX_BYTES,
                "incomplete or oversized native output: "+path)
        meta = checked["files"].get(path)
        if meta is None:
            require(path in PAIR and record(current)==owner["before_outputs"][path],
                    "native build omitted unexpected output: "+path)
        else:
            require(record(current)==meta, "native output does not match its receipt: "+path)
        verify_output_family(path,current)


def plan(source, owner, files, journal, private, public, *, observed=OBSERVED_PARTIAL):
    return _plan(source,owner,files,journal,private,public,
                 check=lambda o,p:approved_partial(o,p,observed),
                 patch=lambda s,o,a,f:patch_regional_archive(s,o,a,{p:f[p] for p in PATHS}))


def _plan(source, owner, files, journal, private, public, *, check, patch):
    verify_inventory(source,owner,files)
    require(type(journal) is dict and journal.keys() ==
            {"schema","inventory","download","source","workshop","next","current"} and
            type(journal["schema"]) is int and journal["schema"]==1 and
            type(journal["next"]) is int and journal["next"]==len(order(files)) and journal["current"] is None and
            journal["inventory"]==record(canonical_json(files))["sha256"],
            "retry requires the original fully transferred workshop")
    require(type(private) is dict and private.keys()==RESET|{ARCHIVE,ENGINE_REQUEST} and
            type(public) is dict and public.keys()==RESET|CONTROLS and PATHS <= files.keys(),
            "recovery inputs do not cover the exact compiler scope")
    token = scope_bytes(owner)
    owner_blob = canonical_json(owner)
    require(public[OWNER]==owner_blob and public[ARCHIVE]==private[ARCHIVE] and public[REQUEST]==token and
            public[HANDOFF]==handoff(owner,files) and record(private[ENGINE_REQUEST])==files[ENGINE_REQUEST],
            "public receipt is not owned by the leased compiler")
    check(owner,public)

    reset = []
    total = 0
    for path in sorted(RESET):
        old, current = private[path], public[path]
        meta = files.get(path)
        for blob in (old,current):
            require(blob is None or (type(blob) is bytes and 2 <= len(blob) <= MAX_BYTES),
                    "recovery table exceeds scope: "+path)
            total += len(blob or b"")
        require(total <= 2*MAX_TOTAL, "recovery data exceeds its aggregate bound")
        require((old is None and meta is None) or (old is not None and record(old)==meta),
                "private compiler preimage differs: "+path)
        if path in MAPS:
            require(type(current) is bytes and record(current)==source["files"][MAPS[path]],
                    "post-geography map does not match its source overlay: "+path)
        if current != old:
            reset.append(("public",Replacement(path,current,old)))

    new_owner,archive = patch(source,owner,private[ARCHIVE],files)
    after_owner = canonical_json(new_owner)
    after_files = dict(files,**{ARCHIVE:record(archive),OWNER:record(after_owner)})
    verify_inventory(source,new_owner,after_files)
    after_state = dict(journal,inventory=record(canonical_json(after_files))["sha256"])
    steps = (
        ("public",Replacement(REQUEST,token,None)),
        *(("public",Replacement(p,public[p],None))
          for p in (RECEIPT,OUTPUT,ERROR,STAGE) if public[p] is not None),
        ("private",Replacement(ARCHIVE,private[ARCHIVE],archive)),
        ("private",Replacement(OWNER,owner_blob,after_owner)),
        ("public",Replacement(ARCHIVE,public[ARCHIVE],archive)),
        ("public",Replacement(OWNER,owner_blob,after_owner)),
        *reset,
        ("public",Replacement(HANDOFF,public[HANDOFF],handoff(new_owner,after_files))),
        ("journal",Replacement("state.json",canonical_json(journal),canonical_json(after_state))),
        ("public",Replacement(ENGINE_REQUEST,None,private[ENGINE_REQUEST])),
        ("public",Replacement(REQUEST,None,token)),
    )
    return new_owner,after_files,steps
