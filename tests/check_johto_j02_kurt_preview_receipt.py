"""J02 Kurt-only read-only preview contract plus official Azalea terrain check.

Synthetic Ruby object scaffolding exists only in memory. The actual preview
producer supplies the event pages; no room file, event overlay, or ID is
issued. Creator terrain remains immutable and cannot stand in for the room.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
import johto_visual as visual
from build_johto_events import event_page, ruby
from johto_j02_interior_triage import (
    REVIEWED, AZALEA, _method, catalog,
)
from johto_j19_mapid_bindings import AUTHOR_SHA256, LEDGER_COMMIT, bindings_from_reviewed_ledger
from johto_j19_dry_candidates import _step, _surface
from johto_j19_mapid_static_references import _return_page
from server.ruby_marshal import RubyObject, loads, text
from check_johto_j19_official_terrain_receipt import SIZE, member, sha

OWNER = "JOHTO/AZALEA_KURT"
LEGACY_HOST = 603
LEGACY_INTERIOR = 696
SOURCE_AZALEA = 82


def source_contract():
    reviewed = {path: (ROOT / path).read_bytes() for path in REVIEWED}
    inherited = catalog(reviewed, visual.NEW_MAPS, visual.CHERRYGROVE_BUSINESSES,
                        visual.CHERRYGROVE_HOUSES, visual.REGIONAL_INTERIORS, visual.AZALEA_EXISTING_SERVICES)
    kurt = next(row for row in inherited["interiors"] if row["legacy_map_id"] == LEGACY_INTERIOR)
    ruby_handler = _method(reviewed[AZALEA].decode("utf-8"), "kurt")
    if kurt["candidate_status"] != "mission_and_item_candidate" or "claim_kurt_ball" not in ruby_handler:
        raise ValueError("Kurt's ownership and progression receipt is not the reviewed one")
    return kurt


def _event(room, name):
    matches = [event.attrs for event in room.attrs["@events"].values()
               if isinstance(event, RubyObject) and text(event.attrs.get("@name")) == name]
    if len(matches) != 1:
        raise ValueError("Expected one exact preview event: " + name)
    return matches[0]


def _parameters(event):
    pages = event.get("@pages")
    if type(pages) is not list or len(pages) != 1:
        raise ValueError("Preview door must have one native page")
    return _return_page(pages[0].attrs)


def exercise_preview(*, azalea_story, missing_service=False, duplicate_service=False):
    if type(azalea_story) is not bool:
        raise ValueError("Preview story selector must be explicit")
    key = LEGACY_INTERIOR
    if visual.REGIONAL_INTERIORS[key] != (LEGACY_HOST, (39, 17), "Casa de Azalea", "house"):
        raise ValueError("Preview source changed, no old Kurt coordinates accepted")
    # No room is synthesized beyond the minimum mock object needed to run the
    # real case. We deliberately exclude generic house build paths.
    outside = ruby("RPG::Map", events={})
    resident = ruby("RPG::Event", id=1, name=b"QA_TEMPLATE_RESIDENT", x=6, y=8,
                    pages=[event_page(script="BlueJohtoPilot.neighbor")])
    previous_exit = ruby("RPG::Event", id=2, name=b"QA_TEMPLATE_EXIT", x=7, y=9,
                         pages=[event_page(warp=(600, 4, 4), touch=True)])
    existing = {2: previous_exit}
    if not missing_service:
        existing[1] = resident
    if duplicate_service:
        other = deepcopy(resident)
        other.attrs.update({"@id": 3, "@name": b"QA_DUPLICATE_RESIDENT"})
        existing[3] = other
    template = ruby("RPG::Map", events=existing)
    saved = deepcopy(template)
    in_memory = {LEGACY_HOST: outside, 682: template}
    with patch.object(visual, "REGIONAL_INTERIORS", {key: visual.REGIONAL_INTERIORS[key]}):
        visual.add_regional_doors(in_memory, azalea_story=azalea_story)
    inside = in_memory[key]
    if template != saved or sorted(in_memory) != [LEGACY_HOST, 682, key]:
        raise ValueError("Unowned preview templates changed")
    if len(outside.attrs["@events"]) != 1 or len(inside.attrs["@events"]) != 2:
        raise ValueError("Unexpected dependencies in the Kurt-only recipe")
    enter = _event(outside, "JH_HOUSE_696_ENTER")
    exit_ = _event(inside, "JH_HOUSE_696_EXIT")
    actor = _event(inside, "QA_TEMPLATE_RESIDENT")
    script_page = actor["@pages"][0].attrs
    commands = [value.attrs for value in script_page["@list"]]
    callback = "BlueJohtoAzalea.kurt" if azalea_story else "BlueJohtoPilot.regional_resident"
    if ([x["@code"] for x in commands] != [355, 0] or commands[0]["@parameters"] != [callback.encode("ascii")]
            or script_page["@trigger"] != 0):
        raise ValueError("The exact named actor was not attached to Kurt's conditional preview recipe")
    old, back = _parameters(enter), _parameters(exit_)
    source, interior_return = [enter["@x"], enter["@y"]], [exit_["@x"], exit_["@y"]]
    if (old, back, source, interior_return) != (
            (0, LEGACY_INTERIOR, 7, 8, 2, 0), (0, LEGACY_HOST, 39, 18, 2, 0), [39, 17], [7, 9]):
        raise ValueError("Preview trigger/return command lost its exact native identity")
    return {"owner": OWNER, "legacy_origin_id": LEGACY_HOST, "legacy_interior_id": key,
            "exterior_legacy_trigger": source, "native_legacy_ingress_parameters": old,
            "interior_legacy_return_trigger": interior_return, "native_legacy_egress_parameters": back,
            "legacy_callback": callback, "source_events_generated_in_fixture_only": True}


def official_exterior(archive, ledger_bytes, tool, contract):
    archive = archive.resolve(strict=True)
    if not archive.is_file() or archive.stat().st_size != SIZE or sha(archive.read_bytes()) != AUTHOR_SHA256:
        raise ValueError("Official source archive not the reviewed one")
    bindings_from_reviewed_ledger(ledger_bytes)
    ledger = json.loads(ledger_bytes)
    rows = [x for x in ledger["maps"] if x["source_id"] == SOURCE_AZALEA]
    if len(rows) != 1 or rows[0]["title"] != "Azalea Town":
        raise ValueError("No authoritative source identity for Azalea")
    b = rows[0]
    raw = member(tool, archive, "Map082.rxdata")
    if sha(raw) != b["sha256"]:
        raise ValueError("Official Azalea raw map differs from registered author geometry")
    room = loads(raw)
    maps = loads(member(tool, archive, "MapInfos.rxdata"))
    info = maps.get(SOURCE_AZALEA) if isinstance(maps, dict) else None
    if (not isinstance(info, RubyObject) or info.name != "RPG::MapInfo"
            or text(info.attrs.get("@name")) != b["title"] or room.attrs.get("@tileset_id") != b["tileset"]):
        raise ValueError("Official map index and tileset are not the registered owner")
    palettes = loads(member(tool, archive, "Tilesets.rxdata"))
    terrain = _surface(room, palettes)
    door = tuple(contract["exterior_legacy_trigger"])
    return_landing = tuple(contract["native_legacy_egress_parameters"][2:4])
    def describe(point):
        mask = terrain.dry_mask.get(point)
        return {"legacy_coordinate_examined": point, "plain_mask": mask,
                "known_plain_and_has_open_direction": mask is not None and mask != 15}
    return {"official_source_id": SOURCE_AZALEA, "existing_mapid_lab_id": b["id"],
            "source_key": b["key"], "source_raw_sha256": b["sha256"], "source_author_pinned_sha256": AUTHOR_SHA256,
            "physical_map_dimensions": terrain.size, "native_source_events": 0,
            "historic_trigger_vs_official_terrain": describe(door),
            "historic_return_vs_official_terrain": describe(return_landing),
            "both_legacy_cells_are_reciprocally_dry": (
                _step(terrain, door, "South") == return_landing and _step(terrain, return_landing, "North") == door),
            "selected_official_portal": None, "seller_or_npc_present_in_official_source": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    tool = shutil.which("7zz") or shutil.which("7z")
    if tool is None:
        parser.exit(1, "No 7-Zip tool; no substitute package.\n")
    source_contract()
    result = exercise_preview(azalea_story=True)
    muted = exercise_preview(azalea_story=False)
    physical = official_exterior(args.archive, args.ledger.read_bytes(), tool, result)
    print(json.dumps({"status": "JOHTO_J02_KURT_PREVIEW_CONTRACT_ONLY", "preview": result,
                      "non_story_callback": muted["legacy_callback"],
                      "official_exterior": physical, "verified_owner_source_git_blobs": REVIEWED,
                      "ledger_commit": LEDGER_COMMIT, "installation_or_distribution_rights": False,
                      "can_install": False,
                      "remaining": ["verified physical Kurt interior source/asset rights and mounted owner receipt",
                                    "review and authorize both exterior doors/landing and return in native geometry",
                                    "separate native compile and gameplay gates"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
