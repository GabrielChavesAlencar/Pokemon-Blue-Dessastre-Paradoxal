"""Galar Windows candidate boundary: pure planning, no mutation or publishing.

The real installer must supply audited native catalogs, approved claims, an
observed base revision, and rollback data. This module never opens a user save.
"""
from hashlib import sha256
import json
import re
from pathlib import PurePosixPath

AUTHOR_PHASES=("G01A","G01B","G02","G03","G04","G05","G06","G07")

SHARED_CATALOGS=frozenset(("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/trainer_types.dat",
                           "Data/trainers.dat","Data/items.dat","Data/encounters.dat","Data/map_metadata.dat"))
SCRIPT=re.compile(r"Plugins/Blue Galar MapID/Galar[A-Za-z0-9]+\.rb\Z")
ASSET=re.compile(r"(?:Graphics/(?:Tilesets|Characters|Battlers|Pictures)|Audio/(?:BGM|BGS|ME|SE))/(?:BlueGalar|GalarMapID_)[a-zA-Z0-9_.-]+\.(?:png|ogg|wav)\Z")
D=re.compile(r"[a-f0-9]{64}\Z")
REV=re.compile(r"[a-f0-9]{40}\Z")

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(data):
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def hex64(x):
    return isinstance(x,str) and bool(D.fullmatch(x))

def valid_rel(value):
    if not isinstance(value,str) or "\\" in value or ":" in value:
        return False
    path=PurePosixPath(value)
    return bool(value) and not path.is_absolute() and path.as_posix()==value and ".." not in path.parts

def make_plan(*,base,requested,programmed,previous_owned,authenticate_previous,map_registry,catalog_assertion,cache):
    """Return an inert candidate plan, even when the requested package is not approved."""
    need(isinstance(base,dict) and set(base)=={"platform","revision","sha256","files"} and
         base["platform"]=="MapID-Windows" and isinstance(base["revision"],str) and REV.fullmatch(base["revision"]) and
         hex64(base["sha256"]) and isinstance(base["files"],dict),"exact Windows base revision required")
    need(isinstance(programmed,dict) and tuple(sorted(programmed))==AUTHOR_PHASES and
         all(isinstance(x,dict) and set(x)=={"head","source_sha256","scope"} and isinstance(x["head"],str) and
             REV.fullmatch(x["head"]) and hex64(x["source_sha256"]) and x["scope"]=="galar-windows"
             for x in programmed.values()),"every authored package cohort must be pinned")
    need(isinstance(requested,dict) and requested and isinstance(cache,dict),
         "candidate input and verified cache metadata required")
    need(all(valid_rel(ne) for ne in requested) and len({f.casefold() for f in requested})==len(requested),
         "unsafe or ambiguous Windows relative path")
    known_case={f.casefold():f for f in base["files"] if valid_rel(f)}
    need(len(known_case)==len(base["files"]) and
         all(known_case.get(f.casefold(),f)==f for f in requested),"case-only alias or unsafe base path")
    need(isinstance(previous_owned,dict) and
         all(valid_rel(f) and hex64(v) and base["files"].get(f)==v for f,v in previous_owned.items()),
         "previous owned cohort does not match observed base files")
    need(not previous_owned or (callable(authenticate_previous) and
         authenticate_previous(base["sha256"],previous_owned) is True),"unauthenticated prior Galar-owned manifest")
    changed={}
    reused=[]
    needs_download=set()
    for rel,row in sorted(requested.items()):
        need(isinstance(row,dict) and set(row)=={"phase","sha256","bytes","kind"} and
             row["phase"] in AUTHOR_PHASES and hex64(row["sha256"]) and
             type(row["bytes"]) is int and row["bytes"]>0,"unverified candidate file shape")
        old=base["files"].get(rel)
        need(old is None or hex64(old),"base preimage differs")
        kind=row["kind"]
        is_new=old is None
        previously_galar=previous_owned.get(rel)==old and not is_new
        if rel in SHARED_CATALOGS:
            # Shared catalogs are allowed only as a row-preserving typed
            # merge, never as an unrelated compiled game snapshot.
            guard=catalog_assertion.get(rel,{})
            need(kind=="catalog_merge" and old and guard.get("base")==old and guard.get("merged")==row["sha256"] and
                 hex64(guard.get("protected_before")) and guard.get("protected_before")==guard.get("protected_after") and
                 guard.get("only_galar_rows_added") is True,"shared map/tileset catalog would overwrite other content")
        elif re.fullmatch(r"Data/Map7[0-9]{3}\.rxdata",rel):
            mid=int(rel[8:-7])
            slot=map_registry.get(mid,{})
            need(kind=="galar_map" and slot.get("owner")=="galar" and slot.get("state") in ("reserved","candidate","active") and
                 (is_new or previously_galar),"map overlaps an installed or non-Galar ID")
        elif SCRIPT.fullmatch(rel):
            need(kind=="galar_script" and (is_new or previously_galar),"unapproved namespaced region script")
        else:
            need(kind=="galar_asset" and bool(ASSET.fullmatch(rel)) and (is_new or previously_galar),
                 "path is not an owned namespaced Galar asset")
        if old==row["sha256"]:
            reused.append(rel)
            continue
        entry=cache.get(row["sha256"],{})
        if entry.get("sha256")!=row["sha256"] or entry.get("bytes")!=row["bytes"] or entry.get("verified") is not True:
            needs_download.add(row["sha256"])
        changed[rel]={"before":old,"after":row["sha256"],"bytes":row["bytes"],"phase":row["phase"]}
    # No installer enablement or consent state belongs in the candidate manifest.
    body={"platform":"MapID-Windows","scope":"galar","platform_base":base["revision"],
          "platform_base_sha256":base["sha256"],"source_cohorts":programmed,
          "changed":changed,"reused":reused,"unavailable_digests":sorted(needs_download),
          "rollback":{f:{"restore_sha256":r["before"],"expected_candidate":r["after"]} for f,r in changed.items()},
          "programming_plan_only":True,
          "install_enabled":False,"release_enabled":False,"save_files_touched":False}
    return {**body,"plan_sha256":digest(body)}

def verify_native_gate(plan,checks,artifact_assert):
    """Validate integration evidence for future review; intentionally does not enable deployment."""
    need(isinstance(plan,dict) and plan.get("scope")=="galar" and plan.get("platform")=="MapID-Windows" and
         plan.get("install_enabled") is False and
         plan.get("plan_sha256")==digest({k:v for k,v in plan.items() if k!="plan_sha256"}),"changed candidate plan")
    need(callable(artifact_assert) and isinstance(checks,dict) and
         set(checks)=={"installer","npc_roundtrip","new_game","disposable_continue","rollback","protected_base"},
         "missing native checks")
    for name,receipt in checks.items():
        need(isinstance(receipt,dict) and receipt.get("candidate")==plan["plan_sha256"] and
             receipt.get("verified_native") is True and receipt.get("user_saves_touched") is False and
             artifact_assert(name,receipt) is True,"incorrect native proof for "+name)
    return {"candidate":plan["plan_sha256"],"native_checks_verified":True,
            "still_not_installed":True,"still_not_published":True}
