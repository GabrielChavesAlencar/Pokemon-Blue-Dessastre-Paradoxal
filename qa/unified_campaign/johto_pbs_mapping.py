"""Pure, donor-only Johto metadata and encounters transforms (Essentials 21.1).

Never pass merged/native PBS: an old Johto ID may name a Kanto map there.
Expected section IDs must come from independent donor scope evidence.
"""
from __future__ import annotations

import re
from collections.abc import Mapping

from .johto_mapping import MAX_ENGINE_INT, RemapBlocked, RemapPlan, map_id

# See the v21.1 GameData::MapMetadata::SCHEMA and editor_properties. Of
# these the first value of HealingSpot and the whole DiveMap are MapIDs.
# MapPosition/MapSize are region-map canvas data, not references to RMXP maps.
MAP_METADATA_KEYS = frozenset(b"""
Name Outdoor ShowArea Bicycle BicycleAlways HealingSpot Weather
MapPosition DiveMap DarkMap SafariMap SnapEdges StillReflections Dungeon
BattleBack WildBattleBGM TrainerBattleBGM WildVictoryBGM TrainerVictoryBGM
WildCaptureME MapSize Environment Flags
""".split())
ENCOUNTER_TYPES = frozenset(b"""
Land LandDay LandNight LandMorning LandAfternoon LandEvening PokeRadar
Cave CaveDay CaveNight CaveMorning CaveAfternoon CaveEvening
Water WaterDay WaterNight WaterMorning WaterAfternoon WaterEvening
OldRod GoodRod SuperRod RockSmash HeadbuttLow HeadbuttHigh BugContest
""".split())

BOM = b"\xef\xbb\xbf"
WS = rb"[ \t]*"
SEP = WS + b"," + WS
NUMBER = rb"[0-9]{1,10}"
MAP = rb"[0-9]{1,3}"
MAP_CAPTURE = rb"(?P<map_id>" + MAP + b")"
META_SECTION = re.compile(WS + rb"\[" + WS + MAP_CAPTURE + WS + rb"\]" + WS)
ENC_SECTION = re.compile(
    WS + rb"\[" + WS + MAP_CAPTURE + rb"(?:" + SEP + rb"(?P<version>" + NUMBER +
    rb"))?" + WS + rb"\]" + WS
)
KEY_VALUE = re.compile(WS + rb"(?P<key>[A-Za-z][A-Za-z0-9_]*)" + WS + b"=(?P<value>.*)")
HEALING_VALUE = re.compile(
    WS + MAP_CAPTURE + SEP + rb"(?P<x>" + NUMBER + b")" + SEP + rb"(?P<y>" + NUMBER + b")" + WS
)
DIVE_VALUE = re.compile(WS + MAP_CAPTURE + WS)
METHOD = re.compile(
    WS + rb"(?P<method>[A-Za-z][A-Za-z0-9_]*)" + rb"(?:" + SEP + rb"(?P<chance>" + NUMBER + rb"))?" + WS
)
SLOT = re.compile(
    WS + rb"(?P<weight>" + NUMBER + b")" + SEP + rb"[A-Za-z][A-Za-z0-9_]*" + SEP +
    rb"(?P<min>" + NUMBER + rb")(?:" + SEP + rb"(?P<max>" + NUMBER + rb"))?" + WS
)


def engine_unsigned(value):
    return type(value) is int and 0 <= value <= MAX_ENGINE_INT


def check_plan(plan):
    if not isinstance(plan, RemapPlan):
        raise RemapBlocked("invalid_remap_plan", "PBS")


def check_scope(rows, plan, *, metadata):
    check_plan(plan)
    where = "PBS/map_metadata" if metadata else "PBS/encounters"
    if isinstance(rows, (bytes, str, Mapping)):
        raise RemapBlocked("invalid_pbs_scope", where)
    try:
        rows = list(rows)
    except TypeError as error:
        raise RemapBlocked("invalid_pbs_scope", where) from error
    expected = set()
    for item in rows:
        if metadata:
            good = map_id(item) and item in plan.old_to_target
            key = item
        else:
            good = (isinstance(item, (tuple, list)) and len(item) == 2 and
                    map_id(item[0]) and item[0] in plan.old_to_target and engine_unsigned(item[1]))
            key = tuple(item) if good else None
        if not good or key in expected:
            raise RemapBlocked("invalid_pbs_scope", where)
        expected.add(key)
    if not expected:
        raise RemapBlocked("empty_pbs_scope", where)
    return expected


def lines(content, where):
    if not isinstance(content, bytes) or b"\0" in content:
        raise RemapBlocked("invalid_pbs_bytes", where)
    try:
        content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise RemapBlocked("invalid_pbs_encoding", where) from error
    if b"\r" in content.replace(b"\r\n", b""):
        raise RemapBlocked("invalid_pbs_newline", where)
    for no, line in enumerate(content.splitlines(keepends=True), 1):
        prefix = BOM if no == 1 and line.startswith(BOM) else b""
        body = line[len(prefix):]
        code = body.rstrip(b"\r\n").split(b"#", 1)[0]
        yield f"{where}:{no}", prefix, code, body[len(code):]


def replace_map_token(data, token, new_id, *, start=0, padded=False):
    a, b = token.span("map_id")
    a, b = a + start, b + start
    original = data[a:b]
    if int(original) == new_id:
        return data
    digits = str(new_id).encode("ascii")
    if padded or original.startswith(b"0"):
        digits = digits.zfill(len(original))
    return data[:a] + digits + data[b:]


def require_section(key, expected, seen, where):
    if key in seen:
        raise RemapBlocked("duplicate_pbs_section", where)
    if key not in expected:
        raise RemapBlocked("section_outside_donor_scope", where)
    seen.add(key)


def rewrite_metadata(content, plan, *, expected_ids):
    """Rewrite only the approved donor headers, HealingSpot, and DiveMap."""
    expected = check_scope(expected_ids, plan, metadata=True)
    seen, keys, out = set(), None, []
    for where, prefix, code, suffix in lines(content, "PBS/map_metadata"):
        stripped = code.lstrip(b" \t")
        if stripped.startswith(b"["):
            header = META_SECTION.fullmatch(code)
            if not header:
                raise RemapBlocked("invalid_metadata_section", where)
            old = int(header["map_id"])
            require_section(old, expected, seen, where)
            code = replace_map_token(code, header, plan.old_to_target[old], padded=True)
            keys = set()
        elif stripped:
            if keys is None:
                raise RemapBlocked("property_before_section", where)
            prop = KEY_VALUE.fullmatch(code)
            if not prop or prop["key"] not in MAP_METADATA_KEYS:
                raise RemapBlocked("unknown_metadata_property", where)
            key = prop["key"]
            if key in keys:
                raise RemapBlocked("duplicate_metadata_property", where)
            keys.add(key)
            if key == b"HealingSpot" or key == b"DiveMap":
                parts = (HEALING_VALUE if key == b"HealingSpot" else DIVE_VALUE).fullmatch(prop["value"])
                if not parts or (key == b"HealingSpot" and any(
                    not engine_unsigned(int(parts[axis])) for axis in ("x", "y")
                )):
                    raise RemapBlocked("malformed_metadata_map_reference", where)
                target = plan.resolve(int(parts["map_id"]), where)
                code = replace_map_token(code, parts, target, start=prop.start("value"))
        out.append(prefix + code + suffix)
    if seen != expected:
        raise RemapBlocked("missing_expected_sections", "PBS/map_metadata")
    return b"".join(out)


def rewrite_encounters(content, plan, *, expected_sections):
    """Rewrite only the map component of donor headers [MapID[, version]]."""
    expected = check_scope(expected_sections, plan, metadata=False)
    seen, methods, out = set(), None, []
    for where, prefix, code, suffix in lines(content, "PBS/encounters"):
        stripped = code.lstrip(b" \t")
        if stripped.startswith(b"["):
            header = ENC_SECTION.fullmatch(code)
            if not header:
                raise RemapBlocked("invalid_encounter_section", where)
            old, version = int(header["map_id"]), int(header["version"] or b"0")
            if not engine_unsigned(version):
                raise RemapBlocked("invalid_encounter_version", where)
            require_section((old, version), expected, seen, where)
            code = replace_map_token(code, header, plan.old_to_target[old], padded=True)
            methods = set()
        elif stripped:
            if methods is None:
                raise RemapBlocked("encounter_before_section", where)
            if stripped[:1].isdigit():
                slot = SLOT.fullmatch(code)
                if not methods or not slot:
                    raise RemapBlocked("malformed_encounter_slot", where)
                weight, minimum = int(slot["weight"]), int(slot["min"])
                maximum = int(slot["max"] or slot["min"])
                if not (0 < weight <= MAX_ENGINE_INT and 0 < minimum <= maximum <= MAX_ENGINE_INT):
                    raise RemapBlocked("invalid_encounter_slot_numbers", where)
            else:
                method = METHOD.fullmatch(code)
                if not method or method["method"] not in ENCOUNTER_TYPES:
                    raise RemapBlocked("unknown_encounter_method", where)
                key, chance = method["method"], int(method["chance"] or b"0")
                if not engine_unsigned(chance):
                    raise RemapBlocked("invalid_encounter_step_chance", where)
                if key in methods:
                    raise RemapBlocked("duplicate_encounter_method", where)
                methods.add(key)
        out.append(prefix + code + suffix)
    if seen != expected:
        raise RemapBlocked("missing_expected_sections", "PBS/encounters")
    return b"".join(out)
