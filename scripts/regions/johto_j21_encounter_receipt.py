"""Pure J21 comparison: no I/O, engine, inventory authority or progress gate.

compare(inventory_json, receipt_json=None, *, opt_in=False) accepts UTF-8
bytes from the caller. The first argument must be the exact pinned J21 JSON.
An explicitly supplied receipt needs opt_in=True here and in its declaration:

  schema: 1
  kind: JOHTO_J21_DETACHED_ENCOUNTER_OBSERVATION
  region: JOHTO
  scope: PINNED_PREVIEW_INVENTORY_MAPS_ONLY
  opt_in: true
  provenance: {kind: OPERATOR_SUPPLIED_DETACHED_SNAPSHOT_RECEIPT,
               inventory_sha256: <exact inventory SHA-256>,
               snapshot_sha256: <declared detached snapshot SHA-256>}
  observations: [{map_id: <one of the inventory's maps>, version: <integer>,
                  coverage: COMPLETE|PARTIAL|NOT_OBSERVED,
                  methods: [<literal native method names>]}]

COMPLETE is an explicit assertion that absence of any method in that single
map/version was observed (an empty list is allowed). PARTIAL attests only
the listed names. NOT_OBSERVED has no names. Omitted rows are not observed.
A receipt is an unverified declaration, not proof of the snapshot, its
source, authorization, existence in the engine or gameplay.
"""
from __future__ import annotations

import hashlib
import json
import re


INVENTORY_SHA256 = "c1f283f5bdc15888e492659d9a6d53447f70b2cc06dd4db4bf7001f21bd6a799"
INVENTORY_KIND = "JOHTO_J21_NATIVE_PREVIEW_ENCOUNTER_SOURCE_INVENTORY"
INVENTORY_SCOPE = "DECLARED_ENCOUNTER_METHODS_IN_TRACKED_PRIVATE_MAIN_PREVIEW_PIPELINE_ONLY"
RECEIPT_KIND = "JOHTO_J21_DETACHED_ENCOUNTER_OBSERVATION"
SCOPE = "PINNED_PREVIEW_INVENTORY_MAPS_ONLY"
PROVENANCE_KIND = "OPERATOR_SUPPLIED_DETACHED_SNAPSHOT_RECEIPT"
HASH = re.compile(r"[0-9a-f]{64}", re.ASCII)
METHOD = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}", re.ASCII)
COVERAGES = ("COMPLETE", "PARTIAL", "NOT_OBSERVED")
MAX_JSON_BYTES = 128 * 1024
MAX_OBSERVATIONS = 256
MAX_METHODS = 128
MAX_VERSION = 9999  # Receipt safety bound, not a claim about engine limits.


def _pairs(items):
    output = {}
    for key, value in items:
        if key in output:
            raise ValueError("Duplicate JSON field: " + key)
        output[key] = value
    return output


def _not_json(value):
    raise ValueError("Non-JSON value: " + value)


def _json(data, label):
    if type(data) is not bytes or not 1 <= len(data) <= MAX_JSON_BYTES:
        raise ValueError(label + " must be a bounded UTF-8 JSON byte string")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_not_json)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(label + " is not a supported UTF-8 JSON document") from exc


def _keys(obj, expected, label):
    if type(obj) is not dict or set(obj) != expected:
        raise ValueError("Unexpected JSON fields in " + label)


def _version(value):
    return type(value) is int and 0 <= value <= MAX_VERSION


def _method(value):
    return type(value) is str and METHOD.fullmatch(value) is not None


def _baseline(data):
    if (type(data) is not bytes or not 1 <= len(data) <= MAX_JSON_BYTES
            or hashlib.sha256(data).hexdigest() != INVENTORY_SHA256):
        raise ValueError("Inventory is not the exact pinned J21 artifact")
    inv = _json(data, "inventory")
    if (type(inv) is not dict or type(inv.get("schema")) is not int or inv.get("schema") != 1
            or (inv.get("kind"), inv.get("region"), inv.get("scope")) != (
                INVENTORY_KIND, "JOHTO", INVENTORY_SCOPE)
            or type(inv.get("map_records")) is not list):
        raise ValueError("Pinned inventory schema mismatch")
    records = {}
    for row in inv["map_records"]:
        mid, version = row["legacy_preview_map_id"], row["encounter_version"]
        values = row["declared_methods"]
        if (type(mid) is not int or not 1 <= mid <= 999 or not _version(version)
                or (mid, version) in records or type(values) is not list or not values):
            raise ValueError("Duplicate or invalid native map/version in pinned inventory")
        methods = set()
        for entry in values:
            m = entry["method"]
            if not _method(m) or m in methods:
                raise ValueError("Duplicate or invalid method in pinned inventory")
            methods.add(m)
        records[mid, version] = methods
    return records, inv["source_commit"]


def _observations(data, allowed_maps):
    doc = _json(data, "receipt")
    _keys(doc, {"schema", "kind", "region", "scope", "opt_in", "provenance", "observations"}, "receipt")
    if (type(doc["schema"]) is not int or doc["schema"] != 1 or doc["opt_in"] is not True
            or (doc["kind"], doc["region"], doc["scope"]) != (RECEIPT_KIND, "JOHTO", SCOPE)):
        raise ValueError("Wrong receipt version, scope, region or opt-in")
    provenance = doc["provenance"]
    _keys(provenance, {"kind", "inventory_sha256", "snapshot_sha256"}, "receipt provenance")
    digest = provenance["snapshot_sha256"]
    if (provenance["kind"] != PROVENANCE_KIND or provenance["inventory_sha256"] != INVENTORY_SHA256
            or type(digest) is not str or HASH.fullmatch(digest) is None):
        raise ValueError("Receipt must declare a detached snapshot and this exact inventory")
    rows = doc["observations"]
    if type(rows) is not list or len(rows) > MAX_OBSERVATIONS:
        raise ValueError("Invalid observation list")
    result = {}
    for row in rows:
        _keys(row, {"map_id", "version", "coverage", "methods"}, "observation")
        mid, version, coverage, methods = (row[k] for k in ("map_id", "version", "coverage", "methods"))
        if (type(mid) is not int or mid not in allowed_maps or not _version(version)
                or type(coverage) is not str or coverage not in COVERAGES
                or type(methods) is not list or len(methods) > MAX_METHODS
                or (coverage == "NOT_OBSERVED" and methods)
                or any(not _method(m) for m in methods)):
            raise ValueError("Invalid or out-of-scope map/version/method observation")
        if (mid, version) in result or len(set(methods)) != len(methods):
            raise ValueError("Duplicate map/version or method; no merging or deduplication")
        result[mid, version] = (coverage, set(methods))
    return result, digest


def compare(inventory_json: bytes, receipt_json: bytes | None = None, *, opt_in: bool = False) -> dict:
    """Return JSON-compatible evidence labels with no engine or authorization claims."""
    if type(opt_in) is not bool or (receipt_json is not None and not opt_in):
        raise ValueError("Applying a receipt requires an explicit boolean opt-in")
    expected, inventory_source_commit = _baseline(inventory_json)
    observed, snapshot_claim = ({}, None) if receipt_json is None else _observations(
        receipt_json, {mid for mid, _ in expected})
    references, extras, other_versions = [], [], []
    for mid, version in sorted(expected):
        coverage, methods = observed.get((mid, version), ("NOT_OBSERVED", set()))
        for method in sorted(expected[mid, version]):
            if method in methods:
                status = "DECLARED_PRESENT"
            elif coverage == "COMPLETE":
                status = "DECLARED_MISSING_IN_COMPLETE_OBSERVATION"
            else:
                status = "NOT_OBSERVED"
            references.append({"map_id": mid, "version": version, "method": method,
                               "coverage": coverage, "status": status})
    for mid, version in sorted(observed):
        coverage, methods = observed[mid, version]
        if (mid, version) not in expected:
            other_versions.append({"map_id": mid, "version": version, "coverage": coverage})
        for method in sorted(methods - expected.get((mid, version), set())):
            extras.append({"map_id": mid, "version": version, "method": method,
                           "coverage": coverage, "status": "DECLARED_NOT_IN_PINNED_INVENTORY"})
    return {
        "schema": 1, "kind": "JOHTO_J21_ENCOUNTER_RECEIPT_COMPARISON",
        "region": "JOHTO", "scope": SCOPE,
        "inventory_sha256": INVENTORY_SHA256, "inventory_source_commit": inventory_source_commit,
        "receipt_applied": snapshot_claim is not None, "declared_snapshot_sha256": snapshot_claim,
        "independently_verified_snapshot": False, "source_or_distribution_authority": None,
        "observed_native_game_state": None,
        "expected_methods": references, "extra_declared_methods": extras,
        "other_declared_versions": other_versions
    }
