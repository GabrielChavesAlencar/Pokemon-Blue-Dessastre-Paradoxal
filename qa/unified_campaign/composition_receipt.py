"""Bind a proposed Johto composition to explicit staging evidence, not a release.

The caller must collect genuine evidence independently; neither this receipt
nor a matching digest attests to native compilation, gameplay or ownership
of a live installation. There is no filesystem or save access in this module.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping

from qa.unified_campaign.johto_mapping import RemapBlocked, RemapPlan, map_id

SCHEMA = "blue-unified-composition-stage-v1"
DONOR_SHA256 = "74e727875803f70b3c0598b6b88fe5d79717df849ba1b888fae0583c09202a49"
SHA = re.compile(r"[0-9a-f]{64}\Z")
PROOF_ROLES = frozenset({"mapinfos", "tilesets", "connections", "metadata", "encounters"})


def digest_value(value, where):
    if not isinstance(value, str) or not SHA.fullmatch(value):
        raise RemapBlocked("invalid_evidence_digest", where)
    return value


def exact_digests(mapping, expected, where):
    if (not isinstance(mapping, Mapping) or set(mapping) != set(expected)
            or {type(k) for k in mapping} != {type(k) for k in expected}):
        raise RemapBlocked("evidence_scope_mismatch", where)
    return {k: digest_value(mapping[k], f"{where}/{k}") for k in sorted(expected)}


def occupied_ids(values):
    try:
        items = tuple(values)
    except TypeError as error:
        raise RemapBlocked("invalid_target_census", "target") from error
    if any(not map_id(mid) for mid in items) or len(items) != len(set(items)):
        raise RemapBlocked("invalid_target_census", "target")
    # An empty list does not establish an existing engine namespace.
    if not items:
        raise RemapBlocked("missing_target_census", "target")
    return frozenset(items)


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def build_receipt(plan, *, donor_archive, donor_maps, target_occupied, target_mapinfos,
                  target_tilesets, protected_maps, staged_protected, staged_maps, staged_shared):
    """Create a deterministic receipt for a sandbox composition proposal.

    Protected maps are all occupied target maps, including external endpoints.
    Johto may only fill verified vacant IDs, never replace existing maps.
    """
    if type(plan) is not RemapPlan:
        raise RemapBlocked("missing_remap_plan", "plan")
    if donor_archive != DONOR_SHA256:
        raise RemapBlocked("wrong_johto_archive", "donor")
    occupied = occupied_ids(target_occupied)
    sources = frozenset(plan.old_to_target)
    destinations = frozenset(plan.old_to_target.values())
    if destinations & occupied:
        raise RemapBlocked("destination_occupied", "plan")
    if not plan.allowed_external <= occupied:
        raise RemapBlocked("external_endpoint_not_in_census", "plan")
    raw = exact_digests(donor_maps, sources, "donor/maps")
    preserved = exact_digests(protected_maps, occupied, "target/maps")
    if exact_digests(staged_protected, occupied, "staging/protected") != preserved:
        raise RemapBlocked("protected_map_content_changed", "staging")
    rebuilt = exact_digests(staged_maps, destinations, "staging/maps")
    shared = exact_digests(staged_shared, PROOF_ROLES, "staging/shared")
    target = {"mapinfos": digest_value(target_mapinfos, "target/mapinfos"),
              "tilesets": digest_value(target_tilesets, "target/tilesets"),
              "protected_maps": [[mid, preserved[mid]] for mid in sorted(occupied)]}
    payload = {
        "schema": SCHEMA, "state": "staging_only", "release_authorized": False,
        "donor": {"region": "JOHTO", "archive_sha256": donor_archive},
        "target": target, "external": sorted(plan.allowed_external),
        "remapped_maps": [[mid, dst, raw[mid], rebuilt[dst]]
                          for mid, dst in sorted(plan.old_to_target.items())],
        "result_shared": shared,
    }
    return {"payload": payload, "sha256": hashlib.sha256(canonical(payload)).hexdigest()}


def verify_receipt(receipt, plan, **evidence):
    """Compare against freshly and separately supplied staging evidence."""
    expected = build_receipt(plan, **evidence)
    try:
        equal = type(receipt) is dict and canonical(receipt) == canonical(expected)
    except (TypeError, ValueError, RecursionError):
        equal = False
    if not equal:
        raise RemapBlocked("composition_evidence_mismatch", "receipt")
    return expected
