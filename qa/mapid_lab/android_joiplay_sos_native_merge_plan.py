"""Authenticated native six-file merge retry."""

import re

from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF, order, verify_inventory
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, CACHE, ENGINE_REQUEST, ERROR, MAX_RUBY, OWNER, OUTPUT, RECEIPT, REQUEST, STAGE,
    canonical_json, record, require, validate_cache, validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement,UpgradePlan,handoff
from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD, RECORD as PRELOAD_RECORD
from qa.mapid_lab.android_joiplay_sos_native_merge_archive import seal_merged_archive
from qa.mapid_lab.android_joiplay_sos_native_merge import OBSERVED,plan_merged
from qa.mapid_lab.android_joiplay_sos_retry_plan import CONTROLS,LOG,exact_sos_failure

def plan(source, owner, transport, journal, archive, stock_cache, stock_engine, current, pbs, bound_plugins, *, pairs=OBSERVED):
    validate_owner(source,owner)
    verify_inventory(source,owner,transport)
    require(owner["schema"]==2 and transport.get(PRELOAD)==PRELOAD_RECORD and
            type(journal) is dict and journal.get("inventory")==record(canonical_json(transport))["sha256"] and
            journal.get("next")==len(order(transport)) and journal.get("current") is None,
            "official preload recovery was not completed on this workshop")
    require(type(current) is dict and current.keys()==CONTROLS and
            all(current[k] is None for k in (ENGINE_REQUEST,ERROR,OUTPUT,RECEIPT)) and current[STAGE]==b"compiler",
            "compiler needs to be stopped before any final output")
    boot=(owner["nonce"]+","+owner["scope_digest"]).encode("ascii")
    require(current[REQUEST]==boot and record(boot)==transport[REQUEST],"SOS compile request is not owned")
    exact_sos_failure(current[LOG])
    require(record(archive)==owner["compiler"] and record(stock_engine)==transport[ENGINE_REQUEST],
            "private compiler or stock engine trigger differs")
    expected_cache=owner["before_outputs"][CACHE]
    require((expected_cache is None and stock_cache is None and CACHE not in transport) or
            (type(stock_cache) is bytes and record(stock_cache)==expected_cache==transport.get(CACHE)),
            "private plugin cache differs")
    cached=current[CACHE]
    require(type(cached) is bytes and 0<len(cached)<=MAX_RUBY and cached!=stock_cache,
            "missing native plugin cache")
    bindings=source["plugin_bindings"]
    require(bound_plugins.keys()==bindings.keys() and
            all(record(bound_plugins[k])==source["files"][row["source"]] for k,row in bindings.items()),
            "unowned compiler plugin input")
    validate_cache(cached,bindings,bound_plugins)

    fixed,count=plan_merged(source,transport,pbs,pairs=pairs)
    require(count>0,"no audited SOS restore")
    private_updates=[("private",Replacement(path,pbs[path][0],fixed[path])) for path in sorted(fixed)]
    public_updates=[("public",Replacement(path,pbs[path][1],fixed[path])) for path in sorted(fixed)
                    if pbs[path][1]!=fixed[path]]
    require(any(op.path=="PBS/pokemon.txt" for _,op in public_updates),"Slowpoke source not in repair")
    patched=seal_merged_archive(archive,owner["nonce"])
    upgraded_owner=dict(owner,compiler=record(patched))
    validate_compiler_archive(patched,upgraded_owner)
    upgraded=dict(transport)
    upgraded.update({path:record(raw) for path,raw in fixed.items()})
    upgraded.update({ARCHIVE:upgraded_owner["compiler"],OWNER:record(canonical_json(upgraded_owner))})
    verify_inventory(source,upgraded_owner,upgraded)
    new=UpgradePlan(upgraded_owner,upgraded,record(canonical_json(upgraded))["sha256"],(
        Replacement(ARCHIVE,archive,patched),
        Replacement(OWNER,canonical_json(owner),canonical_json(upgraded_owner)),
        Replacement(HANDOFF,handoff(owner,transport),handoff(upgraded_owner,upgraded)),
    ))
    a,o,h=new.replacements
    return new,(
        ("public",Replacement(REQUEST,boot,None)),
        ("private",a),("private",o),
        ("public",a),("public",o),*private_updates,*public_updates,
        ("public",Replacement(CACHE,cached,stock_cache)),
        ("public",Replacement(STAGE,b"compiler",None)),
        ("public",Replacement(LOG,current[LOG],None)),
        ("public",h),
        ("journal",Replacement("state.json",canonical_json(journal),
                               canonical_json(dict(journal,inventory=new.inventory_sha256)))),
        ("public",Replacement(ENGINE_REQUEST,None,stock_engine)),
        ("public",Replacement(REQUEST,None,boot)),
    )
