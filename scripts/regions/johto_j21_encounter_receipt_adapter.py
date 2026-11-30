"""Build a detached J21 receipt body from already supplied plain records.

No engine calls or file I/O. The authorized caller projects a real native
record's map, version, id and types.keys, without passing types' values:

  {map_id: int, version: int, native_key: "<map>_<version>",
   methods: [str, ...], coverage: "PARTIAL" | "COMPLETE"}

Essentials v21.1 (ea7b5d56d2436591160983c4e641a2ceee2d875a)
Data/Scripts/010_Data/002_PBS data/013_Encounter.rb exposes these
properties. GameData::Encounter.get may return version 0 for a missing
requested version, so the caller must use the ACTUAL returned record's
identity, not the lookup arguments. The explicit native key is checked,
not corrected. The caller asserts coverage for every supplied record;
an omitted record or an empty input never asserts absence.
"""
from __future__ import annotations

import json

from johto_j21_encounter_receipt import (
    HASH,
    INVENTORY_SHA256,
    MAX_JSON_BYTES,
    MAX_METHODS,
    MAX_OBSERVATIONS,
    METHOD,
    PROVENANCE_KIND,
    RECEIPT_KIND,
    SCOPE,
    _baseline,
    _version,
)


RECORD_FIELDS = {"map_id", "version", "native_key", "methods", "coverage"}
RECORD_COVERAGES = ("PARTIAL", "COMPLETE")


def build_receipt_body(
    inventory_json: bytes,
    records: list[dict],
    *,
    declared_snapshot_sha256: str,
    opt_in: bool = False,
) -> dict:
    """Return a JSON-compatible declaration; caller provenance is not authenticated."""
    if opt_in is not True:
        raise ValueError("The detached receipt requires explicit opt-in")
    if type(declared_snapshot_sha256) is not str or HASH.fullmatch(declared_snapshot_sha256) is None:
        raise ValueError("Supply the declared detached snapshot SHA-256")
    if type(records) is not list or len(records) > MAX_OBSERVATIONS:
        raise ValueError("Supply a bounded list of plain native record projections")
    baseline, _ = _baseline(inventory_json)
    allowed_maps = {mid for mid, _ in baseline}
    observations = []
    seen = set()
    for record in records:
        if type(record) is not dict or set(record) != RECORD_FIELDS:
            raise ValueError("Record must contain only map/version/key/methods and explicit coverage")
        mid, version, native_key, methods, coverage = (
            record[k] for k in ("map_id", "version", "native_key", "methods", "coverage")
        )
        if (type(mid) is not int or mid not in allowed_maps or not _version(version)
                or type(native_key) is not str or native_key != f"{mid}_{version}"
                or type(coverage) is not str or coverage not in RECORD_COVERAGES
                or type(methods) is not list or len(methods) > MAX_METHODS
                or any(type(name) is not str or METHOD.fullmatch(name) is None for name in methods)):
            raise ValueError("Out-of-scope or inconsistent native map/version/key/method projection")
        if (mid, version) in seen or len(set(methods)) != len(methods):
            raise ValueError("Duplicate native record or method; records are never merged")
        seen.add((mid, version))
        observations.append({"map_id": mid, "version": version, "coverage": coverage, "methods": sorted(methods)})
    observations.sort(key=lambda row: (row["map_id"], row["version"]))
    body = {
        "schema": 1,
        "kind": RECEIPT_KIND,
        "region": "JOHTO",
        "scope": SCOPE,
        "opt_in": True,
        "provenance": {
            "kind": PROVENANCE_KIND,
            "inventory_sha256": INVENTORY_SHA256,
            "snapshot_sha256": declared_snapshot_sha256,
        },
        "observations": observations,
    }
    # Keep the body within the unchanged comparator's limit under compact
    # UTF-8 JSON encoding. The caller decides whether and where to encode it.
    if len(json.dumps(body, separators=(",", ":"), ensure_ascii=True)) > MAX_JSON_BYTES:
        raise ValueError("Compact receipt body exceeds the existing receipt limit")
    return body
