"""Prepare an ordered, read-only handoff for the HS01 Windows QA mount.

This stage never installs or authorizes any write, runs the engine, or opens
a save. The later installer must independently recheck the sealed base and
use an isolated target plus an atomic index swap.
"""
from __future__ import annotations

from hashlib import sha256

from opening_index_delta import MAPS, prepare as prepare_index
from qa_reservations import is_digest, require
from server.ruby_marshal import RubyObject, loads


def digest(blob, expected, label, limit=16_000_000):
    require(isinstance(blob, bytes) and 0 < len(blob) <= limit and
            is_digest(expected) and sha256(blob).hexdigest() == expected,
            f"bytes differ from the reviewed {label}")
    return expected


def build(*, mapinfos_bytes, registry_bytes, approval, inventory, candidates,
          detached_geometry, geometry_report, candidate_index, index_report,
          candidate_maps, package, verify_final_receipt):
    require(callable(verify_final_receipt), "independent final-map witness is missing")
    index_bytes, expected_report = prepare_index(
        mapinfos_bytes=mapinfos_bytes, registry_bytes=registry_bytes, approval=approval,
        inventory=inventory, candidates=candidates, detached_geometry=detached_geometry,
        geometry_report=geometry_report)
    require(index_bytes == candidate_index and index_report == expected_report,
            "the candidate index is not the exact additive index from this QA base")
    base = inventory["base_digest"]
    index_hash = expected_report["candidate_index_sha256"]
    ids = expected_report["added_map_ids"]
    require(isinstance(package, dict) and
            (package.get("schema"), package.get("batch"), package.get("base_digest"),
             package.get("candidate_index_sha256")) == (
                "hisui-qa-opening-package-v1", "hs01_opening", base, index_hash) and
            package.get("activation") is False and package.get("can_install") is False and
            type(package.get("maps_installed")) is int and package["maps_installed"] == 0 and
            package.get("story_placements") == 13 and package.get("door_pages") == 4,
            "unexpected opening package scope, base or event coverage")

    def by_key(rows):
        require(isinstance(rows, list) and len(rows) == len(MAPS) and
                all(isinstance(row, dict) and isinstance(row.get("stable_key"), str) for row in rows),
                "missing or malformed opening map evidence")
        found = {row["stable_key"]: row for row in rows}
        require(found.keys() == MAPS.keys(), "wrong or duplicate opening map key")
        return found

    sources = by_key(geometry_report["archive"])
    rows = by_key(package.get("maps"))
    proofs = by_key(package.get("candidate_receipts"))
    expected_files = {key.replace(":", "_") + ".candidate.rxdata" for key in MAPS}
    require(isinstance(candidate_maps, dict) and candidate_maps.keys() == expected_files,
            "missing or extra files in the candidate-map archive")
    steps = []
    for key, (_, _, size) in MAPS.items():
        row, proof = rows[key], proofs[key]
        name = key.replace(":", "_") + ".candidate.rxdata"
        map_id = ids[key]
        source_hash, final_hash = sources[key]["blob_sha256"], row.get("candidate_map_sha256")
        require(row.get("reserved_map_id") == map_id and row.get("file") == name and
                row.get("source_map_sha256") == source_hash and row.get("sha256") == final_hash and
                source_hash != final_hash and
                type(row.get("native_event_pages")) is int and row["native_event_pages"] > 0,
                "candidate file or identity does not match the reservation")
        blob = candidate_maps[name]
        digest(blob, final_hash, name)
        candidate_map = loads(blob)
        require(isinstance(candidate_map, RubyObject) and candidate_map.name == "RPG::Map" and
                [candidate_map.attrs.get("@width"), candidate_map.attrs.get("@height")] == size and
                isinstance(candidate_map.attrs.get("@events"), dict) and
                len(candidate_map.attrs["@events"]) == row["native_event_pages"] and
                candidate_map.attrs.get("@encounter_list") == [],
                "unexpected map shape, event count or native encounter table")
        expected = {"stable_key": key, "map_id": map_id, "base_digest": base,
                    "candidate_index_sha256": index_hash, "source_map_sha256": source_hash,
                    "candidate_map_sha256": final_hash}
        require(all(proof.get(field) == value for field, value in expected.items()) and
                is_digest(proof.get("proof")) and verify_final_receipt(proof.copy(), blob) is True,
                "no independent final-map proof for this candidate")
        steps.append({"op": "add_map_exclusive", "stable_key": key, "map_id": map_id,
                      "source": name, "target": f"Data/Map{map_id:03d}.rxdata",
                      "candidate_sha256": final_hash, "expected_target": "absent"})
    steps.append({"op": "swap_index_last", "target": "Data/MapInfos.rxdata",
                  "expected_old_sha256": expected_report["original_index_sha256"],
                  "candidate_sha256": index_hash, "retain_original_for_rollback": True})
    return {"schema": "hisui-qa-opening-mount-plan-v1", "target": "windows_disposable_qa",
            "batch": "hs01_opening", "base_digest": base, "inventory_sha256": inventory["report_sha256"],
            "activation": False, "can_install": False, "maps_installed": 0, "steps": steps}
