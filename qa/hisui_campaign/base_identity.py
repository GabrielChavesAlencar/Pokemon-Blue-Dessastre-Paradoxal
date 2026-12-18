"""Build an immutable Hisui QA identity from existing, independently reviewed evidence.

No CLI, network access, game launch, installation, file writes or save parsing.
The caller must supply the exact sealed Windows QA copy and scoped file reader.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re

BASE_SCOPE = "assembled_game_root"
CONTROL = ("Game.exe", "Data/MapInfos.rxdata", "Data/Tilesets.rxdata", "Data/Scripts.rxdata")
REFERENCE_ROOTS = {"data", "pbs", "plugins", "scripts"}
REFERENCE_CONTROL = ("Data/PluginScripts.rxdata", "Data/CommonEvents.rxdata")
REQUIRED_LAYER_COVERAGE = ("johto", "sinnoh")
MAP_NAME = re.compile(r"Data/Map([0-9]{3,9})\.rxdata\Z", re.IGNORECASE)
HEX = re.compile(r"[0-9a-f]{64}\Z")
GIT = re.compile(r"[0-9a-f]{40}\Z")
CENSUSES = (
    "indexed_ids", "map_file_ids", "transfer_destinations", "metadata_ids",
    "connection_ids", "script_references", "save_reopen_references", "pending_pr_reservations",
)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def is_sha(value, pattern=HEX):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def compact(record):
    return json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()


def get_hash(read, path):
    value = read(path)
    need(isinstance(value, bytes) and bool(value), f"missing actual bytes: {path}")
    return sha256(value).hexdigest()


def sealed_identity(*, acquisition, census, listing, read, verify_review):
    """Attest receipt and disk bytes; blank reports and package URLs never qualify."""
    need(acquisition.get("kind") == "windows_disposable_qa" and
         acquisition.get("base_scope") == BASE_SCOPE and
         acquisition.get("personal_saves_present") is False and
         acquisition.get("launcher_executed") is False and
         acquisition.get("installation_modified") is False and
         acquisition.get("input_approval_verified") is True and
         is_sha(acquisition.get("source_revision"), GIT) and
         is_sha(acquisition.get("review_token")), "not a sealed hosted QA base")
    need(census.get("complete") is True and census.get("base_scope") == BASE_SCOPE and
         census.get("source_revision") == acquisition["source_revision"] and
         census.get("review_token") == acquisition["review_token"] and
         verify_review(acquisition, census) is True, "an independent census of this exact base is required")
    inventory = {}
    for name in CENSUSES:
        values = census.get(name)
        need(isinstance(values, list) and all(type(n) is int and n > 0 for n in values) and
             len(values) == len(set(values)), f"unknown or repeated census entries: {name}")
        inventory[name] = sorted(values)

    need(isinstance(listing, (list, tuple)) and all(isinstance(p, str) for p in listing),
         "invalid scoped game file listing")
    need(all(path and "\\" not in path and ":" not in path and
             all(part not in ("", ".", "..") for part in path.split("/")) for path in listing),
         "listing contains unsafe or non-relative paths")
    all_names = {p.lower() for p in listing}
    need(len(all_names) == len(listing) and all(p.lower() in all_names and p in listing for p in CONTROL),
         "colliding or missing canonical controls")
    need(not any(re.search(r"(?:^|/)(?:game(?:_[a-z0-9]+)?|file[ _-]?[a-z0-9]+|save[a-z0-9_-]*)\.(?:rxdata|rvdata2?|sav)\Z",
                           p, re.IGNORECASE) for p in listing), "save-like content cannot be read")
    paths = {}
    for path in listing:
        maybe_map = MAP_NAME.fullmatch(path)
        if not maybe_map:
            continue
        num = int(maybe_map[1])
        need(num > 0 and num not in paths and path == f"Data/Map{num:03}.rxdata",
             "ambiguous physical map filename")
        paths[num] = path

    need(paths and sorted(paths) == inventory["map_file_ids"] == inventory["indexed_ids"],
         "physical maps and MapInfos disagree")
    controls = {name: get_hash(read, name) for name in CONTROL}
    need(controls == acquisition.get("control_sha256") and controls == census.get("control_sha256"),
         "control files differ from the reviewed copy")
    actual_maps = {str(num): get_hash(read, path) for num, path in sorted(paths.items())}
    need(actual_maps == census.get("map_sha256"), "one or more native maps changed after the census")
    # A fresh run must account for the actual compiled plugins, common events,
    # map metadata/connections and loose source files, not only the core maps.
    # Do not treat a missing optional source directory as evidence of coverage:
    # the independently reviewed census must still account for every list.
    need(all(name in listing for name in REFERENCE_CONTROL), "missing compiled reference inputs")
    physical_map_paths = set(paths.values())
    reference_files = sorted(path for path in listing
                             if path.split("/", 1)[0].lower() in REFERENCE_ROOTS
                             and path not in CONTROL and path not in physical_map_paths)
    reference_hashes = {path: get_hash(read, path) for path in reference_files}
    need(reference_hashes == acquisition.get("reference_sha256") ==
         census.get("reference_sha256"), "reference files differ from the reviewed copy")
    layers = acquisition.get("regional_coverage")
    need(isinstance(layers, dict) and layers == census.get("regional_coverage"),
         "assembly and census disagree on regional coverage")
    covered = set()
    layer_receipts = {}
    for region in REQUIRED_LAYER_COVERAGE:
        layer = layers.get(region)
        need(isinstance(layer, dict) and layer.get("verified_installed") is True,
             f"missing installed regional coverage: {region}")
        ids = layer.get("map_ids")
        need(isinstance(ids, list) and ids and all(type(mid) is int and mid in paths for mid in ids) and
             len(ids) == len(set(ids)) and covered.isdisjoint(ids),
             f"regional coverage does not match the sealed map set: {region}")
        receipt = layer.get("receipt_path")
        need(isinstance(receipt, str) and receipt in reference_hashes and
             is_sha(layer.get("receipt_sha256")) and
             reference_hashes[receipt] == layer["receipt_sha256"] and
             receipt not in layer_receipts.values(), f"missing or stale regional receipt: {region}")
        covered.update(ids)
        layer_receipts[region] = receipt
    regional_coverage = {region: {"map_ids": sorted(layers[region]["map_ids"]),
                                  "receipt_path": layer_receipts[region],
                                  "receipt_sha256": layers[region]["receipt_sha256"]}
                         for region in REQUIRED_LAYER_COVERAGE}
    records = {"base_scope": BASE_SCOPE, "source_revision": acquisition["source_revision"],
               "control_sha256": controls, "map_sha256": actual_maps, "reference_sha256": reference_hashes,
               "regional_coverage": regional_coverage}
    footprint = sha256(compact(records)).hexdigest()
    need(footprint == census.get("base_digest") and footprint == acquisition.get("base_digest"),
         "the claimed base digest does not match the sealed copy")
    report = {"target": "windows_disposable_qa", "base_scope": BASE_SCOPE, "complete": True, "base_digest": footprint,
                "tilesets_sha256": controls["Data/Tilesets.rxdata"],
              "mapinfos_sha256": controls["Data/MapInfos.rxdata"],
              "regional_coverage": regional_coverage, **inventory}
    report["report_sha256"] = sha256(compact(report)).hexdigest()
    return report
