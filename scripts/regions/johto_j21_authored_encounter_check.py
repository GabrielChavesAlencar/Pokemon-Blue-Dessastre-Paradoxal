"""Inert validator of the two authored Johto J21 encounter PBS fragments.

This is deliberately separate from BlueJohtoMainCompile and from detached
GameData observations. A valid source table cannot set a readiness marker.
"""
from __future__ import annotations

import re

from johto_j21_encounter_receipt import INVENTORY_SHA256, _baseline, _json

SOURCE_GROUPS = {
    "PBS/encounters_johto_routes.txt": "OFFLINE12_ROUTES_29_31",
    "PBS/encounters_johto_azalea_corridor.txt": "PREVIEW_AUTHORED_CORRIDOR_FALLBACK",
}
MAP = re.compile(r"\[([1-9][0-9]{2})(?:,([0-9]{1,4}))?\]", re.ASCII)
METHOD = re.compile(r"([A-Za-z][A-Za-z0-9_]{0,63}),([0-9]{1,3})", re.ASCII)
SLOT = re.compile(r"([0-9]{1,3}),([A-Z][A-Za-z0-9_]{0,63}),([0-9]{1,3}),([0-9]{1,3})", re.ASCII)
MAX_PBS = 32 * 1024


def _intended(inventory_json):
    # Reuse the exact pinned inventory's SHA and already-reviewed schema.
    baseline, commit = _baseline(inventory_json)
    inv = _json(inventory_json, "inventory")
    intended = {name: {} for name in SOURCE_GROUPS}
    reverse = {kind: name for name, kind in SOURCE_GROUPS.items()}
    for row in inv["map_records"]:
        owner = reverse.get(row["group"])
        key = (row["legacy_preview_map_id"], row["encounter_version"])
        if owner is None or key in intended[owner] or key not in baseline:
            raise ValueError("Unexpected J21 source owner or duplicate map/version")
        values = {}
        for info in row["declared_methods"]:
            chance = info["pbs_step_chance"]
            if type(chance) is not int or not 1 <= chance <= 100:
                raise ValueError("Unexpected J21 intended step chance")
            values[info["method"]] = chance
        if set(values) != baseline[key]:
            raise ValueError("Intended J21 methods differ from the pinned source inventory")
        intended[owner][key] = values
    if len(baseline) != 7 or sum(len(methods) for methods in baseline.values()) != 11:
        raise ValueError("J21 intended local coverage changed; review the source inventory")
    return intended, commit


def _read_fragment(blob):
    if type(blob) is not bytes or not 1 <= len(blob) <= MAX_PBS:
        raise ValueError("Encounter source must be a bounded byte fragment")
    records, cur_map, cur_method = {}, None, None
    for line in blob.decode("utf-8").splitlines():
        content = line.split("#", 1)[0].strip()
        if not content:
            continue
        header = MAP.fullmatch(content)
        if header:
            cur_map = (int(header[1]), int(header[2] or "0"))
            if cur_map in records:
                raise ValueError("Duplicate J21 PBS map/version header")
            records[cur_map], cur_method = {}, None
        elif (method := METHOD.fullmatch(content)) is not None and cur_map is not None:
            name, chance = method[1], int(method[2])
            if name in records[cur_map] or not 1 <= chance <= 100:
                raise ValueError("Invalid or duplicate J21 PBS method")
            records[cur_map][name] = {"step_chance": chance, "slots": []}
            cur_method = name
        elif (slot := SLOT.fullmatch(content)) is not None and cur_map is not None and cur_method is not None:
            weight, species, low, high = int(slot[1]), slot[2], int(slot[3]), int(slot[4])
            if not 1 <= weight <= 100 or not 1 <= low <= high <= 100:
                raise ValueError("J21 authored weight/level bounds outside source contract")
            records[cur_map][cur_method]["slots"].append((weight, species, low, high))
        else:
            raise ValueError("Unexpected J21 authored encounter PBS syntax")
    for methods in records.values():
        if not methods:
            raise ValueError("J21 source map has no encounter methods")
        for data in methods.values():
            slots = data["slots"]
            if not slots or sum(slot[0] for slot in slots) != 100:
                raise ValueError("J21 authored encounter weights must sum to 100")
            if len({slot[1].casefold() for slot in slots}) != len(slots):
                raise ValueError("Duplicate species in this Johto-only authored table")
    return records


def verify_authored_fragments(inventory_json: bytes, pbs_fragments: dict[str, bytes]) -> dict:
    """Verify exact source methods/rates and owner; return no native receipt."""
    if type(pbs_fragments) is not dict or set(pbs_fragments) != SOURCE_GROUPS.keys():
        raise ValueError("Supply only the two exact Johto source PBS fragments")
    intended, commit = _intended(inventory_json)
    report = []
    for path, owned in intended.items():
        observed = _read_fragment(pbs_fragments[path])
        found = {key: {m: data["step_chance"] for m, data in methods.items()} for key, methods in observed.items()}
        if found != owned:
            raise ValueError("Authored Johto owner/map/version/method/chance differs from pinned inventory: " + path)
        for (mid, version), methods in sorted(observed.items()):
            for method, body in sorted(methods.items()):
                report.append({"source_path": path, "legacy_map_id": mid, "version": version, "method": method,
                               "pbs_step_chance": body["step_chance"], "species_slots": len(body["slots"])})
    return {"status": "JOHTO_J21_INTENDED_ENCOUNTER_PBS_ONLY", "source_inventory_commit": commit,
            "inventory_sha256": INVENTORY_SHA256, "maps_or_versions": sum(len(r) for r in intended.values()),
            "authored_methods": report, "native_compiled_observation": None, "ready": False, "can_install": False}
