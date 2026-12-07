"""Read-only planning for migrating an already copied v2 compiler workshop.

This module neither writes to Download nor produces a game or compiler receipt.
The caller must obtain bytes under the existing ownership checks and locks.
"""
from dataclasses import dataclass

from qa.mapid_lab.android_integrated_compile_boundary import render
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF, order, verify_inventory
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, OWNER, PREFIX, REQUEST, canonical_json, record, require,
    validate_compiler_archive, validate_owner, validate_source,
)
from qa.mapid_lab.android_integrated_postcompile_plan import approved_normal
from qa.mapid_lab.android_integrated_script_bridge import entries


@dataclass(frozen=True)
class Replacement:
    path: str
    before: bytes | None
    after: bytes | None


@dataclass(frozen=True)
class UpgradePlan:
    owner: dict
    files: dict
    inventory_sha256: str
    replacements: tuple


def handoff(owner, files):
    return canonical_json(dict(schema=1, nonce=owner["nonce"], scope_digest=owner["scope_digest"],
                               file_count=len(files), transport_sha256=record(canonical_json(files))["sha256"]))


def plan(source, owner, files, journal, original, ordinary, old_archive, public_marker):
    ids = validate_source(source)
    validate_owner(source, owner)
    require(owner["schema"] == 2, "only the owned v2 compiler is supported")
    verify_inventory(source, owner, files)
    old_marker = handoff(owner, files)
    require(public_marker == old_marker, "public handoff does not match exact old inventory")
    require(type(journal) is dict and journal.keys() ==
            {"schema","inventory","download","source","workshop","next","current"} and
            type(journal["schema"]) is int and journal["schema"] == 1 and
            journal["inventory"] == record(canonical_json(files))["sha256"] and
            type(journal["next"]) is int and journal["next"] == len(order(files)) and
            journal["current"] is None, "only a fully exported old workshop can be upgraded")
    require(approved_normal(original, ordinary) == record(ordinary), "ordinary compiler preimage differs")
    require(record(old_archive) == owner["compiler"], "old compiler archive differs")
    validate_compiler_archive(old_archive, owner)
    old_main = next(row[2] for row in entries(old_archive) if row[1] == b"Main")
    require(b"JSON.parse(raw)" in old_main and b"JSON.generate(receipt" in old_main,
            "old archive is not the expected JSON-dependent compiler")

    new_archive, request, folder = render(
        ordinary, sorted(ids), owner["scope_digest"], owner["nonce"],
        before_outputs=owner["before_outputs"])
    require(folder == PREFIX + owner["nonce"] and files[REQUEST] == record(request),
            "compiler request changed")
    old_rows, new_rows = entries(old_archive), entries(new_archive)
    require(len(old_rows) == len(new_rows) and
            [a[1] for a,b in zip(old_rows,new_rows) if a != b] == [b"Main"],
            "migration must affect only Main")
    new_main = next(row[2] for row in new_rows if row[1] == b"Main")
    require(b"JSON.parse" not in new_main and b"JSON.generate" not in new_main,
            "new integrated compiler still requires Ruby JSON")
    new_owner = dict(owner, compiler=record(new_archive))
    validate_compiler_archive(new_archive, new_owner)
    new_files = dict(files)
    new_files.update({ARCHIVE: new_owner["compiler"], OWNER: record(canonical_json(new_owner))})
    verify_inventory(source,new_owner,new_files)
    new_marker = handoff(new_owner, new_files)
    return UpgradePlan(new_owner, new_files, record(canonical_json(new_files))["sha256"], (
        Replacement(ARCHIVE, old_archive, new_archive),
        Replacement(OWNER, canonical_json(owner), canonical_json(new_owner)),
        Replacement(HANDOFF, old_marker, new_marker),
    ))


def transaction_steps(upgrade, journal_before, request):
    """Accept only known files. Remove the public launch request first and restore it last."""
    archive, owner, marker = upgrade.replacements
    require((archive.path,owner.path,marker.path) == (ARCHIVE,OWNER,HANDOFF),
            "unexpected recovery paths")
    require(type(request) is bytes and len(request) == 97 and
            record(request) == upgrade.files[REQUEST], "launch interlock digest differs")
    require(type(journal_before) is dict and "inventory" in journal_before and
            journal_before["inventory"] != upgrade.inventory_sha256,
            "invalid old transfer journal")
    return (
        ("public",Replacement(REQUEST,request,None)),
        ("private",archive),("private",owner),
        ("public",archive),("public",owner),("public",marker),
        ("journal",Replacement("state.json",canonical_json(journal_before),
                               canonical_json(dict(journal_before,inventory=upgrade.inventory_sha256)))),
        ("public",Replacement(REQUEST,None,request)),
    )


def pending_steps(steps, observed):
    """Select a unique valid prefix under the lease, without mutating the workshop."""
    expected = {}
    for location, op in steps:
        expected.setdefault((location,op.path),op.before)
    require(type(observed) is dict and observed.keys() == expected.keys(),
            "incomplete recovery observation")
    candidates = [0] if observed == expected else []
    for i,(location,op) in enumerate(steps,1):
        key = (location,op.path)
        require(expected[key] == op.before, "noncontiguous recovery transition")
        expected[key] = op.after
        if observed == expected:
            candidates.append(i)
    require(len(candidates) == 1, "workshop differs from every valid recovery checkpoint")
    return steps[candidates[0]:]
