"""Read-only preflight for future centrally assigned Hisui MapIDs.

It never picks IDs, expands ranges, appends records or writes game files.
An empty registry or a partial target inventory cannot make a slot available.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re

from qa.hisui_campaign.base_identity import REQUIRED_LAYER_COVERAGE, compact

HISUI = "hisui"
NAME = re.compile(r"hisui:[a-z][a-z0-9_]*(?::[a-z][a-z0-9_]*){0,3}\Z")
QA = "windows_disposable_qa"
HISUI_RANGE = (9500, 9999)
CENTRAL_POLICY_PR = 504
BASE_SCOPE = "assembled_game_root"
CENSUSES = (
    "indexed_ids", "map_file_ids", "transfer_destinations", "metadata_ids",
    "connection_ids", "script_references", "save_reopen_references", "pending_pr_reservations",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_digest(s):
    return isinstance(s, str) and bool(re.fullmatch(r"[0-9a-f]{64}", s))


def classify_current(registry):
    owners = {k: row["owner"] for k, row in registry["maps"].items()}
    count = sum(owner == HISUI for owner in owners.values())
    reserved = sum(row["owner"] == HISUI and row["state"] == "reserved"
                   for row in registry["maps"].values())
    return {"schema": registry["schema"], "hisui_records": count, "hisui_reserved": reserved,
            "can_mount": False, "assigns_ids": False}


def reviewed_reservations(registry_bytes, approval, inventory, candidates):
    """Validate a proposed exact assignment, never produce a new assignment.

    PR #504 defines 9500–9999; this does not approve any individual map.
    The trusted central approval must attest the merged policy and exact registry.
    Inventory is obtained from a verified throwaway Windows QA copy and
    independent references; it must attest the source and complete scan.
    """
    require(isinstance(registry_bytes, bytes) and 0 < len(registry_bytes) <= 20_000_000,
            "central registry bytes missing")
    registry_hash = sha256(registry_bytes).hexdigest()
    reg = json.loads(registry_bytes)
    require(isinstance(reg.get("maps"), dict) and isinstance(reg.get("quarantine"), dict),
            "unrecognized central registry structure")
    require(approval.get("state") == "reviewed_central_qa_reservation" and
            approval.get("region") == HISUI and approval.get("target") == QA and
            approval.get("registry_sha256") == registry_hash and
            approval.get("allocation_policy_pr") == CENTRAL_POLICY_PR and
            approval.get("allocation_policy_source") == "main" and
            approval.get("allocation_policy_merged") is True and
            isinstance(approval.get("allocation_policy_revision"), str) and
            re.fullmatch(r"[0-9a-f]{40}", approval["allocation_policy_revision"]) is not None and
            is_digest(approval.get("allocation_policy_sha256")) and
            is_digest(approval.get("approval_sha256")), "central Hisui approval missing")

    require(inventory.get("target") == QA and inventory.get("base_scope") == BASE_SCOPE and
            inventory.get("complete") is True and
            is_digest(inventory.get("base_digest")) and
            is_digest(inventory.get("report_sha256")) and
            approval.get("base_digest") == inventory["base_digest"] and
            approval.get("inventory_sha256") == inventory["report_sha256"],
            "no complete census of the same exact Windows QA base")
    # Verify the bytes beneath the trusted approval's digest, not just
    # a matching digest string on a report whose ID lists could have changed.
    payload = {key: value for key, value in inventory.items() if key != "report_sha256"}
    require(sha256(compact(payload)).hexdigest() == inventory["report_sha256"],
            "census contents differ from the approved report")
    used = set()
    for name in CENSUSES:
        ids = inventory.get(name)
        require(isinstance(ids, list) and all(type(i) is int and i > 0 for i in ids),
                f"missing or malformed census: {name}")
        require(len(ids) == len(set(ids)), f"duplicate census entry: {name}")
        used.update(ids)
    physical = set(inventory["map_file_ids"])
    require(physical and physical == set(inventory["indexed_ids"]),
            "approved map files and index differ")
    layers = inventory.get("regional_coverage")
    require(isinstance(layers, dict) and set(layers) == set(REQUIRED_LAYER_COVERAGE),
            "approved census lacks complete Johto and Sinnoh coverage")
    seen_layer_ids, receipts = set(), set()
    for region in REQUIRED_LAYER_COVERAGE:
        row = layers[region]
        require(isinstance(row, dict), f"invalid coverage: {region}")
        ids = row.get("map_ids")
        receipt = row.get("receipt_path")
        require(isinstance(ids, list) and ids and all(type(i) is int and i in physical for i in ids) and
                len(ids) == len(set(ids)) and seen_layer_ids.isdisjoint(ids) and
                isinstance(receipt, str) and bool(receipt) and receipt not in receipts and
                is_digest(row.get("receipt_sha256")), f"unverified regional coverage: {region}")
        seen_layer_ids.update(ids)
        receipts.add(receipt)
    by_number = {}
    for key, item in reg["maps"].items():
        number = item["id"]
        require(type(number) is int and number > 0 and number not in by_number,
                "ambiguous central owner for MapID")
        by_number[number] = key
    require(all(isinstance(k, str) and k.isdecimal() and k == str(int(k)) and int(k) > 0
                for k in reg["quarantine"]), "ambiguous quarantine list")
    quarantine = {int(number) for number in reg["quarantine"]}
    scope = approval.get("hisui_range")
    require(isinstance(scope, list) and tuple(scope) == HISUI_RANGE and
            all(type(n) is int for n in scope),
            "expected exactly the approved Hisui block (9500–9999)")
    assignments = approval.get("assignments")
    require(isinstance(assignments, dict) and assignments, "no centrally assigned Hisui keys")
    require(set(assignments) == set(candidates), "assignment coverage differs from approved QA batch")
    checked = {}
    for stable, number in assignments.items():
        require(isinstance(stable, str) and bool(NAME.fullmatch(stable)), "foreign or malformed owner")
        require(type(number) is int and scope[0] <= number <= scope[1] and
                number not in used and number not in quarantine and number not in checked.values(),
                f"unsafe Hisui destination: {stable}")
        row = reg["maps"].get(stable)
        require(row and row["owner"] == HISUI and row["state"] == "reserved" and
                row["id"] == number and by_number[number] == stable and row.get("evidence"),
                f"central reservation missing: {stable}")
        candidate = candidates[stable]
        require(candidate.get("map_id") is None and candidate.get("activation") is False and
                candidate.get("standalone_candidate") is True,
                "candidate already active or not a functional standalone map")
        checked[stable] = number
    return {"checked_reservations": checked, "base_digest": inventory["base_digest"],
            "registry_sha256": registry_hash, "can_install": False, "activation": False}
