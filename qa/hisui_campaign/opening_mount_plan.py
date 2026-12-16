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

OPENING_PAGES = {
    "hisui:jubilife_coast_village": {
        "HISUI_HS01_MEET_LAVENTON": 0, "HISUI_HS01_RECOVER_ARC_PHONE": 0,
        "HISUI_HS01_PRACTICE_LAVENTON": 0, "HISUI_HS01_ENTER_JUBILIFE": 1,
        "HISUI_HS01_VISIT_WALLFLOWER": 0,
        "HISUI_DOOR_WALLFLOWER_QUARTERS": 1, "HISUI_DOOR_MORNING_GALAXY": 1,
    },
    "hisui:your_quarters": {"HISUI_HS01_REST": 0, "HISUI_DOOR_WALLFLOWER_QUARTERS": 1},
    "hisui:galaxy_hall_1f": {
        "HISUI_HS01_REPORT_TO_CYLLENE": 0, "HISUI_HS01_HALL_LAVENTON": 0, "HISUI_DOOR_MORNING_GALAXY": 1,
    },
}


def is_object(obj, class_name):
    return isinstance(obj, RubyObject) and obj.name == class_name


def review_pages(events, stable, width, height):
    expected = OPENING_PAGES[stable]
    positions, labels = set(), set()
    require(len(events) == len(expected), "wrong physical event count")
    for event_id, event in events.items():
        require(type(event_id) is int and event_id > 0 and is_object(event, "RPG::Event"),
                "invalid physical event record")
        a = event.attrs
        x, y, label = a.get("@x"), a.get("@y"), a.get("@name")
        require(type(x) is int and type(y) is int and 0 <= x < width and 0 <= y < height and
                a.get("@id") == event_id and type(a.get("@id")) is int and (x, y) not in positions and
                isinstance(label, bytes), "invalid event ID or occupied tile")
        label = label.decode("ascii")
        require(label in expected and label not in labels, "unexpected or duplicate event name")
        positions.add((x, y))
        labels.add(label)
        door = label.startswith("HISUI_DOOR_")
        pages = a.get("@pages")
        require(isinstance(pages, list) and len(pages) == 1 and is_object(pages[0], "RPG::Event::Page"),
                "unexpected event page count")
        page = pages[0].attrs
        require(type(page.get("@trigger")) is int and page["@trigger"] == expected[label] and
                (not door or page.get("@through") is True), "unexpected event trigger")
        commands = page.get("@list")
        require(isinstance(commands, list) and len(commands) == 2 and
                all(is_object(command, "RPG::EventCommand") for command in commands),
                "unexpected native event commands")
        entry = b"Hisui::BlueOpeningDoorEvents.dispatch(self)" if door else b"Hisui::BlueOpeningInput.dispatch(self)"
        for command, code, params in zip(commands, (355, 0), ([entry], [])):
            data = command.attrs
            require(type(data.get("@code")) is int and data["@code"] == code and
                    type(data.get("@indent")) is int and data["@indent"] == 0 and
                    data.get("@parameters") == params, "unexpected native event command payload")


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
        source_map = loads(detached_geometry[sources[key]["file"]])
        candidate_map = loads(blob)
        require(is_object(source_map, "RPG::Map") and is_object(candidate_map, "RPG::Map") and
                [candidate_map.attrs.get("@width"), candidate_map.attrs.get("@height")] == size and
                isinstance(candidate_map.attrs.get("@events"), dict) and
                len(candidate_map.attrs["@events"]) == row["native_event_pages"] and
                candidate_map.attrs.get("@encounter_list") == [],
                "unexpected map shape, event count or native encounter table")
        attrs = dict(candidate_map.attrs)
        events = attrs.pop("@events")
        require(attrs == {k: v for k, v in source_map.attrs.items() if k != "@events"},
                "candidate changes native terrain, tileset or other non-event data")
        review_pages(events, key, *size)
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


def inspect_target(*, plan, observed, verify_other_files):
    """Classify a separate QA readback; never writes, repairs, or activates it.

    `observed` comes from an independent scan of the copy, not from the
    candidate archive. None means the scanner actually confirmed absence.
    The other-files verifier must compare the whole sealed baseline apart
    from the four listed paths and reject an incomplete scan.
    """
    require(isinstance(plan, dict) and
            plan.get("schema") == "hisui-qa-opening-mount-plan-v1" and
            plan.get("target") == "windows_disposable_qa" and plan.get("batch") == "hs01_opening" and
            is_digest(plan.get("base_digest")) and is_digest(plan.get("inventory_sha256")) and
            plan.get("activation") is False and plan.get("can_install") is False and
            callable(verify_other_files), "invalid QA plan or missing independent verifier")
    steps = plan.get("steps")
    require(isinstance(steps, list) and len(steps) == 4 and all(isinstance(row, dict) for row in steps),
            "expected exactly the three maps followed by the index")
    index = steps[-1]
    require(index.get("op") == "swap_index_last" and index.get("target") == "Data/MapInfos.rxdata" and
            index.get("retain_original_for_rollback") is True and
            is_digest(index.get("expected_old_sha256")) and is_digest(index.get("candidate_sha256")) and
            index["expected_old_sha256"] != index["candidate_sha256"], "invalid QA index step")
    indexed_maps = {}
    for row in steps[:-1]:
        map_id = row.get("map_id")
        require(type(map_id) is int and 9500 <= map_id <= 9999 and
                row.get("op") == "add_map_exclusive" and row.get("target") == f"Data/Map{map_id:03d}.rxdata" and
                row.get("expected_target") == "absent" and row["target"] not in indexed_maps and
                isinstance(row.get("stable_key"), str) and is_digest(row.get("candidate_sha256")),
                "invalid QA map step")
        indexed_maps[row["target"]] = row
    require({row["stable_key"] for row in indexed_maps.values()} == MAPS.keys(),
            "wrong opening map coverage")
    scope = frozenset((*indexed_maps, index["target"]))
    require(isinstance(observed, dict) and observed.keys() == scope and
            all(value is None or is_digest(value) for value in observed.values()),
            "readback cannot distinguish absent, present and unscanned files")
    known = {path for path, row in indexed_maps.items() if observed[path] == row["candidate_sha256"]}
    unexpected = sorted(path for path in indexed_maps if observed[path] is not None and path not in known)
    index_hash = observed[index["target"]]
    if index_hash not in (index["expected_old_sha256"], index["candidate_sha256"]):
        unexpected.append(index["target"])
    untouched = verify_other_files(plan["base_digest"], plan["inventory_sha256"], scope) is True
    if unexpected or not untouched:
        state = "unexpected_change"
    elif index_hash == index["candidate_sha256"]:
        state = "candidate_complete" if len(known) == len(indexed_maps) else "new_index_with_missing_maps"
    elif known:
        state = "partial_maps_with_old_index"
    else:
        state = "baseline_unchanged"
    return {"schema": "hisui-qa-opening-readback-v1", "base_digest": plan["base_digest"],
            "state": state, "expected_maps_present": sorted(known), "unexpected_paths": unexpected,
            "outside_scope_unchanged": untouched, "index_sha256": index_hash,
            "activation": False, "tested_in_game": False}


def plan_rollback(*, plan, observed, verify_other_files, original_index):
    """Derive an exact, inert inverse for a reviewed disposable QA readback.

    The original index must be the retained baseline bytes. Unknown changes
    halt the whole plan rather than silently discarding somebody else's work.
    """
    readback = inspect_target(plan=plan, observed=observed, verify_other_files=verify_other_files)
    require(readback["state"] != "unexpected_change",
            "unknown file change or incomplete scan; refusing to propose removals")
    index = plan["steps"][-1]
    original_hash = digest(original_index, index["expected_old_sha256"], "rollback index")
    result = []
    if readback["index_sha256"] == index["candidate_sha256"]:
        # Remove references before removing any maps, including when an interrupted
        # mount left the new index pointing to an absent map.
        result.append({"op": "restore_index_first", "target": index["target"],
                       "expected_current_sha256": index["candidate_sha256"],
                       "restore_sha256": original_hash, "source": "retained_original_index"})
    present = set(readback["expected_maps_present"])
    for row in reversed(plan["steps"][:-1]):
        if row["target"] in present:
            result.append({"op": "remove_exact_added_map", "target": row["target"],
                           "expected_current_sha256": row["candidate_sha256"],
                           "prior_state": "absent"})
    return {"schema": "hisui-qa-opening-rollback-plan-v1", "target": plan["target"],
            "base_digest": plan["base_digest"], "inventory_sha256": plan["inventory_sha256"],
            "readback_state": readback["state"], "operations": result,
            "activation": False, "executed": False,
            "required_postcheck": "baseline_unchanged"}


def opening_map_identity_receipts(*, plan, observed, verify_other_files, observed_index):
    """Build the file-identity part of the later BlueCampaignSession input.

    Do not turn these into registry passability, story, door, or arrival
    proofs. They describe only what is on disk in the reviewed QA copy.
    """
    verdict = inspect_target(plan=plan, observed=observed, verify_other_files=verify_other_files)
    require(verdict["state"] == "candidate_complete", "incomplete or changed QA candidate")
    index_sha = verdict["index_sha256"]
    digest(observed_index, index_sha, "independently observed MapInfos")
    index = loads(observed_index)
    require(isinstance(index, dict), "candidate index is not a native map index")
    identities = {}
    for row in plan["steps"][:-1]:
        map_id, target = row["map_id"], row["target"]
        entry = index.get(map_id)
        require(is_object(entry, "RPG::MapInfo") and observed[target] == row["candidate_sha256"],
                "indexed MapID differs from the observed and approved candidate")
        identities[str(map_id)] = {
            "indexed": True, "owner": "hisui", "map_id": map_id, "stable_key": row["stable_key"],
            "base_digest": plan["base_digest"], "map_sha256": observed[target],
            "candidate_index_sha256": index_sha, "path": target,
        }
    return {"schema": "hisui-qa-opening-map-identities-v1", "base_digest": plan["base_digest"],
            "inventory_sha256": plan["inventory_sha256"], "identities": identities,
            "verified_on_disk_only": True, "activation": False, "tested_in_game": False}
