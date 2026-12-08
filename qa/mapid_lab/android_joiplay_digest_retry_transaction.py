"""Strictly plan a full compile retry after the stopped Digest failure.

There is no writer here. The caller must authenticate private data, open only the
owned workshop, verify unchanged files against the private transport ledger, and
journal the exact public observations before applying these ordered operations.
"""
from qa.mapid_lab.android_compiler_output_receipt import (
    GEOGRAPHY_REQUIRED_CHANGE, MAX_BYTES, MAX_TOTAL, PAIR,
)
from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED, verify_output_family
from qa.mapid_lab.android_integrated_compile_handoff import (
    HANDOFF, order, scope_bytes, verify_inventory,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, ENGINE_REQUEST, ERROR, KALOS_OPENING, OUTPUT, OVERLAY, OWNER,
    RECEIPT, REQUEST, STAGE, canonical_json, map_file, record, require,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement, handoff
from qa.mapid_lab.android_joiplay_digest_retry_plan import stopped_after_geography, upgrade_archive

MAPS = {"Data/" + map_file(mid): OVERLAY + map_file(mid) for mid in KALOS_OPENING}
RESET = frozenset(STATIC_AUDITED) | MAPS.keys()
CONTROLS = frozenset((ARCHIVE, OWNER, REQUEST, ENGINE_REQUEST, ERROR, STAGE, OUTPUT, RECEIPT, HANDOFF))


def plan(source, owner, files, journal, private, public):
    verify_inventory(source, owner, files)
    require(type(journal) is dict and journal.keys() ==
            {"schema","inventory","download","source","workshop","next","current"} and
            type(journal["schema"]) is int and journal["schema"] == 1 and
            type(journal["next"]) is int and journal["next"] == len(order(files)) and
            journal["current"] is None and journal["inventory"] == record(canonical_json(files))["sha256"],
            "prior workshop was not completely transferred under its own lease")
    require(private.keys() == RESET | {ARCHIVE, ENGINE_REQUEST} and public.keys() == RESET | CONTROLS,
            "unexpected or incomplete digest retry scope")
    stopped_after_geography(public[STAGE], public[ERROR], public[RECEIPT],
                            public[OUTPUT], public[ENGINE_REQUEST])

    before_owner = canonical_json(owner)
    token = scope_bytes(owner)
    require(public[OWNER] == before_owner and public[ARCHIVE] == private[ARCHIVE] and
            public[HANDOFF] == handoff(owner, files) and public[REQUEST] == token and
            record(private[ENGINE_REQUEST]) == files[ENGINE_REQUEST],
            "stopped copy no longer belongs to the completed transfer")

    total = 0
    reset = []
    changed = set()
    for path in sorted(RESET):
        old, live = private[path], public[path]
        meta = files.get(path)
        for blob in (old, live):
            require(blob is None or (type(blob) is bytes and 2 <= len(blob) <= MAX_BYTES),
                    "invalid scoped compile output size: " + path)
            total += len(blob or b"")
        require(total <= MAX_TOTAL * 2, "digest retry exceeds its bounded inventory")
        require((meta is None and old is None) or
                (meta is not None and old is not None and record(old) == meta),
                "private compiler preimage differs: " + path)
        require(live is not None, "post-geography file is absent: " + path)
        if path in MAPS:
            require(record(live) == source["files"][MAPS[path]],
                    "post-geography Kalos map is not its exact overlay: " + path)
        else:
            verify_output_family(path, live)
        if old != live:
            changed.add(path)
            reset.append(("public", Replacement(path, live, old)))

    require(GEOGRAPHY_REQUIRED_CHANGE <= changed and PAIR <= files.keys(),
            "required native geography changes not found")

    new_owner, new_archive = upgrade_archive(source, owner, private[ARCHIVE])
    new_owner_blob = canonical_json(new_owner)
    new_files = dict(files, **{ARCHIVE: record(new_archive), OWNER: record(new_owner_blob)})
    verify_inventory(source, new_owner, new_files)
    new_journal = dict(journal, inventory=record(canonical_json(new_files))["sha256"])
    steps = (
        ("public", Replacement(REQUEST, token, None)),
        ("private", Replacement(ARCHIVE, private[ARCHIVE], new_archive)),
        ("private", Replacement(OWNER, before_owner, new_owner_blob)),
        ("public", Replacement(ARCHIVE, public[ARCHIVE], new_archive)),
        ("public", Replacement(OWNER, before_owner, new_owner_blob)),
        *reset,
        ("public", Replacement(STAGE, public[STAGE], None)),
        ("public", Replacement(ERROR, public[ERROR], None)),
        ("public", Replacement(HANDOFF, public[HANDOFF], handoff(new_owner, new_files))),
        ("journal", Replacement("state.json", canonical_json(journal), canonical_json(new_journal))),
        ("public", Replacement(ENGINE_REQUEST, None, private[ENGINE_REQUEST])),
        ("public", Replacement(REQUEST, None, token)),
    )
    return new_owner, new_files, steps
