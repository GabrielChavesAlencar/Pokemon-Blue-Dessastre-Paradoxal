"""Dormant source-only verification of the Elm floor delta on the exact 990/991 join.

No Windows workflow is attached. The only automated job parses syntax on Linux.
This module is not a launcher, installer, store, publisher, or activation hook.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions"), str(ROOT / "qa/mapid_lab")]
from build_johto_events import EVENT_CLASSES
from build_johto_elm_lab_v1 import table_values
from johto_elm_mapid_export import LAB_GRAPHIC, ROOM_PRE_REBASE_SHA
from johto_jv01_elm_composed_floor import PLAN, FROM_SLOT, TO_SLOT, candidate, digest
from physical_prologue_baseline import compose_verified_baseline, join_proposals
from scripts.mapid_windows.acquire_inputs import acquire_inputs
from scripts.mapid_windows.deployment import all_parents, need
from scripts.mapid_windows.physical_prologue_package import CONNECTIONS, INDEX, PALETTES
from scripts.mapid_windows.stage_checkout import stage_recipe
from server.ruby_marshal import loads, text
from stage import serialize

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-johto-jv01-elm-full-recipe-draft"
LAB_PATH = "Data/Map1074.rxdata"
PINNED_PRE_REBASE_PALETTE_SLOT = 32


def exact_host(runner_temp, seven):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("RUNNER_OS") == "Windows" and
         os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH and
         ROOT == Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True),
         "only the exact hosted source-only Johto QA checkout is supported")
    temp = all_parents(Path(os.environ["RUNNER_TEMP"])).resolve(strict=True)
    zip_tool = all_parents(Path(os.environ["ProgramFiles"]) / "7-Zip" / "7z.exe").resolve(strict=True)
    need(runner_temp == temp and seven == zip_tool and seven.is_file() and
         not runner_temp.is_symlink() and not seven.is_symlink(), "unexpected runner tool or scratch path")
    deployment = Path(os.environ["LOCALAPPDATA"]) / "BlueMapIDLabDeployment"
    need(not os.path.lexists(deployment), "existing deployment is not a scratch build")
    git = shutil.which("git")
    need(bool(git), "missing hosted Git tool")
    return Path(git).resolve(strict=True), deployment


def read_image(override, job, game):
    if LAB_GRAPHIC in override:
        return override[LAB_GRAPHIC]
    # The exact exporter may reuse identical authored pixels already in scratch.
    # This is never applied to an unrelated artwork or to a user's installation.
    verified = job.get("existing_verified_assets_reused", {}).get(LAB_GRAPHIC)
    path = all_parents(game / LAB_GRAPHIC)
    need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(game),
         "missing authored Elm art in exact proposal")
    art = path.read_bytes()
    need(verified is not None and digest(art) == verified, "reused Elm art hash differs from the exporter")
    return art


def inspect_only_proposed_delta(game, stock, override, before_spec, joined, johto):
    data = game / "Data"
    before_raw, before_pal = (data / "MapInfos.rxdata").read_bytes(), (data / "Tilesets.rxdata").read_bytes()
    before_ids = loads(before_raw)
    after_ids = loads(override[INDEX])
    need(digest(before_raw) == before_spec["controls"]["MapInfos"] and
         digest(before_pal) == before_spec["controls"]["Tilesets"] and len(before_ids) == 990 and
         len(after_ids) == 991 and set(after_ids) == set(before_ids) | {1074} and
         all(after_ids[k] == v for k, v in before_ids.items()),
         "exact joined 990→991 map identity drift")
    info = after_ids[1074]
    need(info.attrs["@parent_id"] == 1002 and text(info.attrs["@name"]) == "BlueLab_johto_Elm Laboratory" and
         joined["event_inventory"][1074] == 5 and joined["game_exe_started"] is False and
         joined["installer_created"] is False, "joined Elm proposal is not the witnessed detached export")

    rebased = override[LAB_PATH]
    room = loads(rebased)
    need(room.attrs["@tileset_id"] == joined["added_tileset_id"] and
         joined["proposal_sha256"][LAB_PATH] == digest(rebased) and
         johto["file_sha256"][LAB_PATH] == digest(rebased),
         "joined and standalone exporter lab no longer match")
    inverse = deepcopy(room)
    inverse.attrs["@tileset_id"] = PINNED_PRE_REBASE_PALETTE_SLOT
    exact_prior = serialize(inverse, EVENT_CLASSES)
    need(digest(exact_prior) == ROOM_PRE_REBASE_SHA,
         "exact 991 room no longer reverses to the reviewed pre-rebase bytes")
    art = read_image(override, johto, game)
    atlas_pair = tuple((stock / path).read_bytes() for path in
                       ("Graphics/Tilesets/Inside.png", "Graphics/Characters/Object_Ball.png"))
    report = candidate(rebased, override[PALETTES], art, atlas_pair, pre_rebase=exact_prior)

    table = room.attrs["@data"]
    (w, h, depth), grid = table_values(table.data, 3)
    need((w, h, depth) == (20, 16, 3), "unexpected exact Elm table")
    updated = list(grid)
    for x, y in PLAN:
        k = y * w + x
        need(updated[k] == FROM_SLOT, "refusing to amend a non-original Elm floor")
        updated[k] = TO_SLOT
    table.data = struct.pack("<5I", 3, w, h, depth, len(updated)) + struct.pack(f"<{len(updated)}H", *updated)
    changed = serialize(room, EVENT_CLASSES)
    need(digest(changed) == report["candidate_sha256"], "detached overlay does not match visual candidate")
    proposal = dict(override)
    proposal[LAB_PATH] = changed
    need({key for key in proposal if proposal[key] != override[key]} == {LAB_PATH} and
         all(proposal[k] == override[k] for k in (INDEX, PALETTES, CONNECTIONS)) and
         (data / "MapInfos.rxdata").read_bytes() == before_raw and
         (data / "Tilesets.rxdata").read_bytes() == before_pal and not (data / "Map1074.rxdata").exists(),
         "the candidate touched another path or wrote to the scratch baseline")
    report.update(scope="exact_990_991_detached_source_proposal",
                  final_joined_map1074_binary_checked=True, untouched_proposal_files=len(proposal)-1,
                  changed_proposal_files=[LAB_PATH], installer_created=False, game_exe_started=False)
    return report


def main(tmp, seven):
    git, deployment = exact_host(tmp, seven)
    archive = acquire_inputs(tmp, seven, git)
    stage_recipe(tmp, seven, token=os.getenv("GH_TOKEN"), johto_archive=archive)
    game, before = compose_verified_baseline(tmp)
    overrides, joined, johto, _, _ = join_proposals(game, archive, tmp, seven, before)
    report = inspect_only_proposed_delta(game, ROOT / "game", overrides, before, joined, johto)
    need(not os.path.lexists(deployment), "source-only probe must not create an installed game")
    print("JOHTO_JV01_ELM_EXACT_991_DETACHED_PROPOSAL_OK " + json.dumps(report, sort_keys=True), flush=True)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--runner-temp", required=True, type=Path)
    args.add_argument("--seven", required=True, type=Path)
    a = args.parse_args()
    main(a.runner_temp.resolve(strict=True), a.seven.resolve(strict=True))
