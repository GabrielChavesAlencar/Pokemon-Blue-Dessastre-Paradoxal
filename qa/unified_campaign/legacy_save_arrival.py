"""Check the arrival of a decoded synthetic slot against reviewed profile evidence."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

from qa.unified_campaign import preflight
from qa.unified_campaign.johto_mapping import RemapBlocked, attributes, map_id
from qa.unified_campaign.windows_combined_gate import STATICALLY_PROTECTED
from server.ruby_marshal import loads

AREA = frozenset(range(604, 622))
REGIONAL_RECEIPTS = {"Kanto": preflight.KANTO_RECEIPT, "Johto": preflight.JOHTO_RECEIPT}
COMMIT = re.compile(r"[0-9a-f]{40}\Z")


@dataclass(frozen=True)
class SlotOrigin:
    """Independent, reviewed evidence binding one slot to its original profile."""

    slot_sha256: str
    revision: str
    index_sha256: str
    receipt_sha256: str
    map_sha256: str
    region: str
    symbol: str
    point: tuple[int, int, int, int]


@dataclass(frozen=True)
class Arrival:
    region: str
    symbol: str
    map_sha256: str
    point: tuple[int, int, int, int]


def check_point(point):
    if (type(point) is not tuple or len(point) != 4 or not map_id(point[0]) or
            any(type(value) is not int or value < 0 for value in point[1:]) or point[3] not in (2, 4, 6, 8)):
        raise RemapBlocked("invalid_save_position", "legacy")
    return point


def plan_arrival(source_game, staged_game, *, revision, slot_bytes, position, origin, arrival,
                 verify_passable):
    """Return an arrival for QA. The caller supplies reviewed identity and native passability.

    This reads map evidence from two disposable copies. It does not decode or
    write a save, choose an ID or grant installation readiness.
    """
    source_game = Path(source_game)
    staged_game = Path(staged_game)
    position = check_point(position)
    old_id = position[0]
    if (not isinstance(origin, SlotOrigin) or type(slot_bytes) is not bytes or not slot_bytes or
            not isinstance(revision, str) or not COMMIT.fullmatch(revision) or
            origin.revision != revision or origin.slot_sha256 != sha256(slot_bytes).hexdigest() or
            origin.region not in REGIONAL_RECEIPTS or not origin.symbol or
            origin.point != position or old_id not in AREA):
        raise RemapBlocked("unverified_legacy_slot_origin", "legacy")

    report = preflight.scan(source_game)
    claim = next((row for row in report["maps"] if row["id"] == old_id), None)
    if (report["inventory"]["index_sha256"] != origin.index_sha256 or
            report["receipt_errors"] or claim is None or
            claim["ownership"] != "receipt_hash_match" or claim["receipt_hash_matched"] != [origin.region]):
        raise RemapBlocked("unverified_legacy_map_owner", "legacy")
    if (preflight.digest(source_game / REGIONAL_RECEIPTS[origin.region]) != origin.receipt_sha256 or
            preflight.digest(source_game / preflight.map_path(old_id)) != origin.map_sha256):
        raise RemapBlocked("legacy_profile_evidence_changed", "legacy")

    if (not isinstance(arrival, Arrival) or arrival.region != origin.region or
            arrival.symbol != origin.symbol):
        raise RemapBlocked("unverified_destination_identity", "legacy")
    dest_id, x, y, _ = check_point(arrival.point)
    if origin.region == "Kanto" and arrival.point != position:
        raise RemapBlocked("protected_kanto_save_position", "legacy")
    if origin.region == "Johto" and dest_id in STATICALLY_PROTECTED:
        raise RemapBlocked("protected_destination", "legacy")

    staged_infos, staged_maps, _ = preflight.checked_inventory(staged_game)
    if staged_infos.keys() != staged_maps.keys() or dest_id not in staged_maps:
        raise RemapBlocked("destination_not_indexed_and_physical", "legacy")
    raw = staged_maps[dest_id].read_bytes()
    if sha256(raw).hexdigest() != arrival.map_sha256:
        raise RemapBlocked("unverified_destination_map", "legacy")
    if origin.region == "Kanto":
        claims, matches, _ = preflight.kanto_claims(staged_game, staged_infos, staged_maps)
        if dest_id not in claims & matches:
            raise RemapBlocked("unverified_destination_map", "legacy")
    geometry = attributes(loads(raw), "RPG::Map", "legacy/destination")
    if (type(geometry.get("@width")) is not int or type(geometry.get("@height")) is not int or
            not (0 <= x < geometry["@width"] and 0 <= y < geometry["@height"]) or
            verify_passable(arrival) is not True):
        raise RemapBlocked("destination_arrival_not_passable", "legacy")
    return arrival.point
