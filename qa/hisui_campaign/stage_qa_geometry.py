"""Orchestrate a sealed Hisui geometry batch in memory for later Windows QA.

No module entry point, workflow, installer or filesystem writes. The reviewed
snapshot and serializer have to be supplied by the project's trusted QA host.
"""
from __future__ import annotations

from hashlib import sha256

from approved_map_payloads import detached_native_blob, intake_one, is_digest, require
from qa_reservations import reviewed_reservations
from geometry_serializer import serialize_geometry
from palette_binding import bind_batch_palettes

ACTIVE = {"exterior", "story", "exploration", "service", "request"}
ART_GROUPS = ("exterior", "interior")


def select_batch(*, approved, schedule, batch, read):
    require(approved["activation"] is False and approved["map_ids_assigned"] == 0
            and schedule["schema"] == "hisui-approved-assets-staging-v1"
            and schedule["activation"] is False and schedule["can_install"] is False
            and approved["asset_archive"] == schedule["source_revisions"],
            "source plan must be the inert approved archive")
    lookup = {}
    for group in ART_GROUPS:
        for row in approved["assets"][group]:
            key = row["key"]
            require(key not in lookup, "duplicate archive design")
            lookup[key] = (row, group == "exterior")
    plan = schedule["art_inventory"]
    require(len(plan) == len(lookup) and {row["asset_key"] for row in plan} == lookup.keys(),
            "staging inventory differs from approved archive")
    selected = {}
    for row in plan:
        if row["batch"] != batch:
            continue
        stable = row["map_key"]
        require(row["mode"] == "detached_only" and row["function_class"] in ACTIVE
                and stable and stable not in selected and row["map_id"] is None,
                "refusing a template, duplicate or active asset")
        source, exterior = lookup[row["asset_key"]]
        require(row["source_matrix_sha256"] == source["matrix_sha256"] and
                row["source_png_sha256"] == source["png_sha256"] and
                row["dimensions"] == source["size"], "staging changed archived art")
        selected[stable] = intake_one(source, exterior, read)
    require(selected, "no eligible maps in this batch")
    return selected


def geometry_bundle(*, batch, candidates, registry_bytes, approval, inventory,
                    tile_receipts, enabled_functions, read_native, verify_palette,
                    native_builder=serialize_geometry):
    """Return symbolic RXDATA names plus a report; neither is a game patch.

    A candidate for service/quest maps stays out until its function is separately
    approved. The default writer serializes an empty RPG::Map from the reviewed tiles only.
    No events/encounters/music; never instantiate data from arbitrary uploads.
    """
    require(isinstance(enabled_functions, dict) and set(enabled_functions) == set(candidates),
            "missing declared functions for the selected scenes")
    for stable, evidence in enabled_functions.items():
        require(isinstance(evidence, dict) and evidence.get("scope") == "hisui"
                and evidence.get("function_class") in ACTIVE
                and evidence.get("approved") is True and is_digest(evidence.get("sha256")),
                f"map function was not reviewed: {stable}")
    reservation = reviewed_reservations(registry_bytes, approval, inventory, candidates)
    palettes = bind_batch_palettes(candidates=candidates, receipts=tile_receipts,
                                  inventory=inventory, read_native=read_native,
                                  verify_review=verify_palette)
    output = {}
    report = []
    for stable, candidate in candidates.items():
        palette = palettes[stable]
        require(palette["base_digest"] == reservation["base_digest"], "palette for another QA base")
        raw = detached_native_blob(candidate, palette, native_builder)
        require(isinstance(raw, bytes) and raw.startswith(b"\x04\x08"),
                "native map serializer did not return an RMXP blob")
        filename = stable.replace(":", "__") + ".unbound.rxdata"
        require(filename not in output, "two map keys share one symbolic filename")
        output[filename] = raw
        report.append({
            "stable_key": stable,
            "design": candidate["key"],
            "file": filename,
            "dimensions": [candidate["width"], candidate["height"]],
            "matrix_sha256": candidate["matrix_sha256"],
            "blob_sha256": sha256(raw).hexdigest(),
            "reserved_for_separate_review": reservation["checked_reservations"][stable],
            "installed_map_id": None,
            "native_geometry_passability_verified": False,
            "events_installed": False,
        })
    return output, {
        "schema": "hisui-qa-geometry-bundle-v1", "batch": batch,
        "base_digest": reservation["base_digest"], "archive": report,
        "activation": False, "can_install": False, "maps_installed": 0,
        "data_index_written": False, "tilesets_written": False,
        "scripts_written": False, "save_files_written": False,
    }
