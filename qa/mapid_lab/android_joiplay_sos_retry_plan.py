"""Exact, read-only recovery plan for the stopped SOS parser."""
import re

from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF, order, verify_inventory
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, CACHE, ENGINE_REQUEST, ERROR, MAX_RUBY, OWNER, OUTPUT, RECEIPT, REQUEST, STAGE,
    canonical_json, record, require, validate_cache, validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement,UpgradePlan,handoff
from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD, RECORD as PRELOAD_RECORD
from qa.mapid_lab.android_joiplay_sos_archive_guard import patch_anchored_archive
from qa.mapid_lab.android_joiplay_sos_rewrite_guard import validate_same_conditional_rewrite

LOG="errorlog.txt"
MAX_LOG=128_000
PBS={
    "PBS/pokemon.txt",
    "PBS/pokemon_base_Gen_9_Pack.txt",
    "PBS/pokemon_forms.txt",
    "PBS/pokemon_forms_Gen_9_Pack.txt",
}
PARENT="PBS/Plugins/[DBK] SOS Battles/"
CONTROLS={CACHE,ENGINE_REQUEST,ERROR,LOG,OUTPUT,RECEIPT,REQUEST,STAGE}


def exact_sos_failure(log):
    require(type(log) is bytes and 0<len(log)<=MAX_LOG,"no bounded SOS compiler diagnostic")
    rows=log.decode("utf-8","replace").splitlines()
    starts=[i for i,line in enumerate(rows) if re.fullmatch(r"\[20\d\d-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4}\]",line)]
    require(bool(starts),"no dated SOS diagnostic")
    now=rows[starts[-1]+1:]
    pending=(
        "Exception: RuntimeError",
        "Message: Field 'SLOWBRO' is not a positive integer or 0.",
        "File PBS/pokemon.txt, section SLOWPOKE, key ConditionalSOS",
        "SHELLDER,Water,SLOWBRO,Land,SLOWKING,Land",
        "[v21.1 Hotfixes] Compiler bug fixes.rb:16:in `cast_csv_value'",
    )
    at=0
    for line in pending:
        require(line in now[at:],"last diagnostic was not the exact SOS failure")
        at=now.index(line,at)+1


def plan(source, owner, transport, journal, archive, stock_cache, stock_engine, current, pbs, bound_plugins):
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

    require(type(pbs) is dict and "PBS/pokemon.txt" in pbs and pbs.keys()<=PBS,
            "missing or unexpected SOS source to restore")
    changes=[]
    for path,(private,current_bytes,ref) in sorted(pbs.items()):
        ref_path=PARENT+path.rsplit("/",1)[1]
        require(record(private)==transport.get(path) and record(ref)==transport.get(ref_path),
                "private SOS source or reference is not attested")
        restored,count=validate_same_conditional_rewrite(private,current_bytes,ref)
        require(count>0,"expecting an actual owned SOS rewrite")
        changes.append(("public",Replacement(path,current_bytes,restored)))
    patched=patch_anchored_archive(archive,owner["nonce"])
    upgraded_owner=dict(owner,compiler=record(patched))
    validate_compiler_archive(patched,upgraded_owner)
    upgraded=dict(transport)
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
        ("public",a),("public",o),*changes,
        ("public",Replacement(CACHE,cached,stock_cache)),
        ("public",Replacement(STAGE,b"compiler",None)),
        ("public",Replacement(LOG,current[LOG],None)),
        ("public",h),
        ("journal",Replacement("state.json",canonical_json(journal),
                               canonical_json(dict(journal,inventory=new.inventory_sha256)))),
        ("public",Replacement(ENGINE_REQUEST,None,stock_engine)),
        ("public",Replacement(REQUEST,None,boot)),
    )
