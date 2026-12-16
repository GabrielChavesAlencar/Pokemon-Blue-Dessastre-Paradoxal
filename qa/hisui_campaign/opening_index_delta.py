"""Prepare an additive MapInfos copy for the three reviewed Hisui QA maps.

Only returns bytes and evidence. Never writes a map, registry, or save file;
never enables the new maps or opens a connection from another region.
"""
from __future__ import annotations

from hashlib import sha256

from approved_map_payloads import is_digest, require
from geometry_serializer import number, object_value
from qa_reservations import reviewed_reservations
from server.ruby_marshal import Reader, RubyObject, integer, loads

BATCH = "hs01_opening"
MAPS = {
    "hisui:jubilife_coast_village": ("jubi", "Jubilife", [128, 135]),
    "hisui:your_quarters": ("I01", "Alojamento", [20, 15]),
    "hisui:galaxy_hall_1f": ("I02", "Galaxy Hall - Terreo", [37, 28]),
}
ROOT = "hisui:jubilife_coast_village"
NATIVE_FIELDS = {"@name", "@parent_id", "@order", "@expanded", "@scroll_x", "@scroll_y"}


def emit_info(row):
    require(isinstance(row, RubyObject) and row.name == "RPG::MapInfo" and
            row.attrs.keys() == NATIVE_FIELDS, "unknown MapInfo fields; refusing to rewrite index")
    values = []
    for key, value in row.attrs.items():
        if key == "@name" and isinstance(value, bytes):
            serialized = b'"' + integer(len(value)) + value
        elif key == "@expanded" and type(value) is bool:
            serialized = b"T" if value else b"F"
        elif type(value) is int and key in {"@parent_id", "@order", "@scroll_x", "@scroll_y"}:
            serialized = number(value)
        else:
            raise ValueError("unrecognized MapInfo field value")
        values.append((key, serialized))
    return object_value("RPG::MapInfo", values)


def prepare(*, mapinfos_bytes, registry_bytes, approval, inventory, candidates,
            detached_geometry, geometry_report):
    require(isinstance(mapinfos_bytes, bytes) and 0 < len(mapinfos_bytes) <= 16_000_000 and
            sha256(mapinfos_bytes).hexdigest() == inventory.get("mapinfos_sha256"),
            "MapInfos is not from the sealed Windows QA copy")
    require(set(candidates) == MAPS.keys() and geometry_report.get("batch") == BATCH and
            geometry_report.get("schema") == "hisui-qa-geometry-bundle-v1" and
            geometry_report.get("activation") is False and geometry_report.get("maps_installed") == 0 and
            geometry_report.get("base_digest") == inventory.get("base_digest"),
            "only the reviewed opening geometry bundle is eligible")

    reserved = reviewed_reservations(registry_bytes, approval, inventory, candidates)["checked_reservations"]
    previous = loads(mapinfos_bytes)
    require(isinstance(previous, dict) and sorted(previous) == sorted(inventory["indexed_ids"]) and
            not (set(previous) & set(reserved.values())), "native index differs or contains a reserved ID")
    archive = geometry_report.get("archive")
    require(isinstance(archive, list) and len(archive) == len(MAPS), "incomplete detached map index")
    rows = {row["stable_key"]: row for row in archive}
    require(rows.keys() == MAPS.keys() and {row["file"] for row in archive} == detached_geometry.keys(),
            "detached geometry coverage mismatch")
    seen_names = set()
    for key, (design, _, size) in MAPS.items():
        row = rows[key]
        name = key.replace(":", "__") + ".unbound.rxdata"
        blob = detached_geometry.get(name)
        require(row["design"] == design and row["dimensions"] == size and row["file"] == name and
                row["reserved_for_separate_review"] == reserved[key] and row["installed_map_id"] is None and
                row["events_installed"] is False and isinstance(blob, bytes) and
                is_digest(row["blob_sha256"]) and sha256(blob).hexdigest() == row["blob_sha256"] and
                row["matrix_sha256"] == candidates[key]["matrix_sha256"] and name not in seen_names,
                "unreviewed or altered opening geometry")
        seen_names.add(name)
        obj = loads(blob)
        require(isinstance(obj, RubyObject) and obj.name == "RPG::Map" and
                obj.attrs.get("@events") == {} and obj.attrs.get("@encounter_list") == [] and
                [obj.attrs.get("@width"), obj.attrs.get("@height")] == size,
                "unexpected interactive content in detached geometry")

    # Append to the native plain hash without re-encoding any existing entry.
    # Old symbol/object links keep the same relative numbering and strings
    # keep the original encoding tags, even if Ruby's decoder simplifies them.
    reader = Reader(mapinfos_bytes)
    require(reader.take(1) == b"{" and reader.count() == len(previous),
            "unsupported native root hash representation")
    untouched_records = mapinfos_bytes[reader.i:]
    require(all(isinstance(row, RubyObject) and row.name == "RPG::MapInfo" and
                type(row.attrs.get("@order")) is int for row in previous.values()),
            "unknown existing MapInfo layout")
    last_order = max((row.attrs["@order"] for row in previous.values()), default=0)
    additions = {}
    for counter, (key, (_, name, _)) in enumerate(MAPS.items(), 1):
        additions[reserved[key]] = RubyObject("RPG::MapInfo", {
            "@name": ("[Hisui QA] " + name).encode("ascii"),
            "@parent_id": 0 if key == ROOT else reserved[ROOT],
            "@order": last_order + counter, "@expanded": False, "@scroll_x": 0, "@scroll_y": 0,
        })
    tail = [number(id_) + emit_info(row) for id_, row in additions.items()]
    blob = b"\x04\x08{" + integer(len(previous) + len(tail)) + untouched_records + b"".join(tail)
    require(loads(blob) == {**previous, **additions}, "index changed outside exact Hisui additions")
    return blob, {"schema": "hisui-qa-opening-index-delta-v1", "activation": False,
                  "can_install": False, "base_digest": inventory["base_digest"], "batch": BATCH,
                  "original_index_sha256": inventory["mapinfos_sha256"],
                  "candidate_index_sha256": sha256(blob).hexdigest(),
                  "existing_rows_preserved": len(previous), "rows_added": len(additions),
                  "added_map_ids": dict(reserved),
                  "index_written": False}
