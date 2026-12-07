"""Johto source QA: edit only the independently reviewed composed pre-rebase room."""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import time
from urllib.error import URLError

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT), str(PROJECT / "scripts/regions")]
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from build_johto_events import EVENT_CLASSES
from build_johto_elm_lab_v1 import APPROACH, BALLS, ELM, DOOR, FROM_TOWN, decode_png, encode_png, lab_tileset_png, table_values
from johto_elm_mapid_export import (
    INHERITED_ASSETS, LAB_GRAPHIC, NATIVE_ASSETS, ROOM_PRE_REBASE_SHA, export_payload,
)
import johto_lab_census
import johto_lab_compose
import johto_lab_projection
from johto_elm_qa_composition import ART_SHA, compose, exact_lab_art
from server.ruby_marshal import loads, text
from stage import serialize

PLAN = frozenset((x, y) for x in (9, 10, 11) for y in (9, 10))
FROM_SLOT, TO_SLOT = 1066, 1104
SIZE = (20, 16, 3)
TOWN, LAB = "JOHTO_NEW_BARK_TOWN", "JOHTO_NEW_BARK_ELM_LAB"


def need(ok, error):
    if not ok:
        raise ValueError(error)


def digest(blob):
    return sha256(blob).hexdigest()


def crop_tile(rows, slot, line):
    row, col = divmod(slot - 384, 8)
    return rows[row * 32 + line][col * 128:(col + 1) * 128]


def candidate(raw, palette_blob, art, art_sources, *, pre_rebase=None):
    exact_room = raw if pre_rebase is None else pre_rebase
    need(digest(exact_room) == ROOM_PRE_REBASE_SHA, "reviewed composed room hash differs")
    need(exact_lab_art(art, art_sources), "expected reviewed custom Elm atlas")
    room = loads(raw)
    if pre_rebase is not None:
        undo = copy.deepcopy(room)
        undo.attrs["@tileset_id"] = loads(pre_rebase).attrs["@tileset_id"]
        need(serialize(undo, EVENT_CLASSES) == pre_rebase,
             "exported map differs from exact composed room beyond the palette rebase")
    palettes = loads(palette_blob)
    tid = room.attrs["@tileset_id"]
    need(type(tid) is int and 0 < tid < len(palettes), "composed room lost custom palette binding")
    palette = palettes[tid]
    need(palette.name == "RPG::Tileset" and palette.attrs["@id"] == tid and
         text(palette.attrs["@tileset_name"]) == "BLUE_JOHTO_ELM_INSIDE",
         "composed room does not bind dedicated Elm atlas")
    flags = tuple(table_values(palette.attrs[field].data, 1)[1]
                  for field in ("@passages", "@priorities", "@terrain_tags"))
    old_behavior = tuple(v[FROM_SLOT] for v in flags)
    need(old_behavior == tuple(v[TO_SLOT] for v in flags) and not old_behavior[0] & 15,
         "cosmetic tiles do not have identical dry traversal, priority, and terrain")
    table = room.attrs["@data"]
    shape, original = table_values(table.data, 3)
    need(shape == SIZE and len(room.attrs["@events"]) == 5, "composed room structure changed")
    width, height, _ = shape
    protected = set((*APPROACH, *BALLS, ELM, DOOR, FROM_TOWN))
    protected.update((e.attrs["@x"], e.attrs["@y"]) for e in room.attrs["@events"].values())
    need(not PLAN & protected, "the visual edit overlaps a protected cell")
    changed = copy.deepcopy(room)
    updated = list(original)
    for x, y in PLAN:
        k = y * width + x
        need(original[k] == FROM_SLOT and
             all(original[k + layer * width * height] == 0 for layer in (1, 2)),
             "a planned floor cell is not actually plain floor")
        updated[k] = TO_SLOT
    changed.attrs["@data"].data = (
        struct.pack("<5I", 3, *shape, len(updated)) + struct.pack(f"<{len(updated)}H", *updated))
    after = serialize(changed, EVENT_CLASSES)
    reread = loads(after)
    need(all(reread.attrs[k] == v for k, v in room.attrs.items() if k != "@data"),
         "nonvisual map metadata changed")
    restored = table_values(reread.attrs["@data"].data, 3)[1]
    need({i for i, (a, b) in enumerate(zip(original, restored, strict=True)) if a != b} ==
         {y * width + x for x, y in PLAN}, "tile changes are not exactly six ground cells")

    _, atlas_height, rows = decode_png(art, expected_width=256)
    need(atlas_height == 619 * 32, "missing appended authored atlas row")
    x0, x1, y0, y1 = 8, 13, 8, 11
    def render(grid):
        return [
            b"".join(crop_tile(rows, grid[y * width + x], line) for x in range(x0, x1))
            for y in range(y0, y1) for line in range(32)
        ]
    old_area, new_area = render(original), render(restored)
    changes = {(x0 + px // 32, y0 + py // 32)
               for py, (a, b) in enumerate(zip(old_area, new_area, strict=True))
               for px in range((x1 - x0) * 32) if a[px * 4:px * 4 + 4] != b[px * 4:px * 4 + 4]}
    need(changes == PLAN, "custom-atlas render did not match target cells")
    render_rows = [a + b for a, b in zip(old_area, new_area, strict=True)]
    render = encode_png(320, render_rows)
    need(decode_png(render, expected_width=320)[2] == render_rows, "render round-trip changed pixels")
    return {"baseline": "recipe_424a6226_reviewed_pre_rebase_room",
            "source_room_sha256": digest(raw), "candidate_sha256": digest(after),
            "atlas_sha256": digest(art), "atlas_reviewed_encoding": digest(art) == ART_SHA,
            "palette_sha256": digest(palette_blob), "render_sha256": digest(render),
            "render_crop": "ground_layer_only", "render_size": [320, 96],
            "palette_id_in_sandbox": tid, "size": list(shape), "changed_cells": len(PLAN),
            "protected_cells": len(protected), "unchanged_events": len(room.attrs["@events"]),
            "old_tile": FROM_SLOT, "new_tile": TO_SLOT, "full_tile_behavior": old_behavior,
            "published_assets": False, "installed_map_changed": False,
            "final_map1074_binary_checked": False, "gameplay_tested": False}


def fetch_exact_author_archive():
    # Treat a network timeout as transport only; never retry HTTP denial,
    # unexpected content, or a hash mismatch as if it were transient.
    for attempt in range(1, 4):
        try:
            return source.download()
        except (TimeoutError, URLError) as error:
            cause = getattr(error, "reason", error)
            if not isinstance(cause, TimeoutError):
                raise
            print(f"JOHTO_JV01_AUTHOR_SOURCE_TIMEOUT attempt={attempt} exact_author_url=true", flush=True)
            if attempt == 3:
                raise
            time.sleep(2 * attempt)


def prove_rebased(root, *, seven, source_view, opening_stage, ids, art, arts, raw):
    work = root / ".blue-work"
    stock = root / "game"
    archive = source.cached(work / source.CACHE_NAME)
    author = work / geometry.ROOT
    (author / "Data").mkdir(parents=True)
    pinned_source_maps = [source_view / "Data" / f"Map{i:03d}.rxdata" for i in range(79, 153)]
    for path in [source_view / "Data/MapInfos.rxdata", *pinned_source_maps]:
        shutil.copyfile(path, author / "Data" / path.name)
    census = work / "jv01-jr03.json"
    projection = work / "jv01-jr04.json"
    physical = work / "jv01-jr05"
    johto_lab_census.main(author, archive, census)
    johto_lab_projection.main(census, projection)
    johto_lab_compose.main(seven, archive, author, projection, physical, work / "jv01-jr05.json")
    stock_ids = {int(p.stem[3:]) for p in (stock / "Data").glob("Map[0-9]*.rxdata")}
    johto_ids = {int(p.stem[3:]) for p in (physical / "Data").glob("Map[0-9]*.rxdata")}
    index = (physical / "Data/MapInfos.rxdata").read_bytes()
    tiles = (physical / "Data/Tilesets.rxdata").read_bytes()
    need(len(stock_ids) == 207 and johto_ids == set(range(1000, 1074)) and
         stock_ids.isdisjoint(johto_ids) and set(loads(index)) == stock_ids | johto_ids,
         "detached 281-map physical projection differs")
    read_stage = lambda role: (opening_stage / "Data" / f"Map{ids[role]:03d}.rxdata").read_bytes()
    result = export_payload(
        current_index=index, current_tilesets=tiles,
        current_1002=(physical / "Data/Map1002.rxdata").read_bytes(),
        current_map_ids=frozenset(stock_ids | johto_ids), expected_current_count=281,
        source_79=(author / "Data/Map079.rxdata").read_bytes(),
        source_tilesets=(author / "Data/Tilesets.rxdata").read_bytes(),
        legacy_room=read_stage(LAB), legacy_town=read_stage(TOWN),
        legacy_opening_tilesets=(opening_stage / "Data/Tilesets.rxdata").read_bytes(),
        legacy_room_id=ids[LAB], legacy_town_id=ids[TOWN], authored_lab_art=art,
        decoded_warps=json.loads((PROJECT / "data/regions/johto-stage07-warps.json").read_text("utf-8")),
        decoded_story=json.loads((PROJECT / "data/regions/johto-stage08-story.json").read_text("utf-8")),
        authorized_sprites={path: (stock / path).read_bytes() for path in NATIVE_ASSETS},
        existing_assets={path: (stock / path).read_bytes() for path in INHERITED_ASSETS},
        atlas_sources=arts)
    files = result["files"]
    proof = result["proof"]
    projected = files["Data/Map1074.rxdata"]
    need(proof["before_index"] == 281 and proof["after_index"] == 282 and
         proof["runtime_enabled"] is False and files[LAB_GRAPHIC] == art and
         not (stock / "Data/Map1074.rxdata").exists() and
         not (physical / "Data/Map1074.rxdata").exists(), "isolated exporter scope drifted")
    report = candidate(projected, files["Data/Tilesets.rxdata"], art, arts, pre_rebase=raw)
    need(report["palette_id_in_sandbox"] == proof["new_tileset_id"],
         "rebased room does not bind the exported custom atlas")
    report.update(baseline="exact_exporter_result_on_detached_207_plus_74_projection",
                  qa_map_id=1074, maps_before=281, maps_after_proposed=282,
                  rebased_qa_map1074_binary_checked=True,
                  delivery_990_map1074_binary_checked=False)
    print("JOHTO_JV01_ELM_EXACT_281_REBASE_OK " + json.dumps(report, sort_keys=True), flush=True)


def main(root):
    root = root.resolve(strict=True)
    host = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(root.is_relative_to(host) and root != host and root.name.startswith("jv01-") and
         os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-johto-jv01-elm-composed-floor",
         "only the dedicated hosted scratch runner is supported")
    seven = Path(shutil.which("7z")).resolve(strict=True)
    read = lambda archive, members: geometry.sevenzip_reader(seven, archive, members)
    opening.check_base(root / "game")
    arts = tuple((root / "game" / name).read_bytes() for name in (
        "Graphics/Tilesets/Inside.png", "Graphics/Characters/Object_Ball.png"))
    custom_control = lab_tileset_png(*arts)
    need(exact_lab_art(custom_control, arts), "the official custom-atlas pair did not reproduce")
    print("JOHTO_JV01_EXACT_CUSTOM_ATLAS_OK " + json.dumps({
        "atlas_sha256": digest(custom_control), "native_decades_bytes_verified": True,
        "reviewed_composed_room_verified": False, "assets_published": False,
    }, sort_keys=True), flush=True)
    source_view = geometry.prepare(root / ".blue-work", read=read, fetch=fetch_exact_author_archive)
    preview.prepare_preview(root, project=PROJECT, compact_paths=True)
    stage, receipt = opening.prepare(root, project=PROJECT, read=read, compact_paths=True)
    need(receipt["status"] == "AUTHORED_OPENING_STRUCTURAL_PREVIEW_NOT_PLAYABLE",
         "not the reviewed offline New Bark source stage")
    m = json.loads((stage / "johto-stage.json").read_text(encoding="utf-8"))
    ids = {r["symbol"]: r["destination_id"] for r in m["maps"]}
    read_map = lambda role: (stage / "Data" / f"Map{ids[role]:03d}.rxdata").read_bytes()
    art = (stage / LAB_GRAPHIC).read_bytes()
    raw = compose(lab=read_map(LAB), town=read_map(TOWN), art=art,
                  old_lab=ids[LAB], old_town=ids[TOWN],
                  warps=json.loads((PROJECT / "data/regions/johto-stage07-warps.json").read_text(encoding="utf-8")),
                  story=json.loads((PROJECT / "data/regions/johto-stage08-story.json").read_text(encoding="utf-8")),
                  preserved_author_maps=74, atlas_sources=arts)["qa_room_only_bytes"]
    report = candidate(raw, (stage / "Data/Tilesets.rxdata").read_bytes(), art, arts)
    opening.check_base(root / "game")
    print("JOHTO_JV01_ELM_EXACT_COMPOSED_CROP_OK " + json.dumps(report, sort_keys=True), flush=True)
    prove_rebased(root, seven=seven, source_view=source_view, opening_stage=stage, ids=ids,
                  art=art, arts=arts, raw=raw)
    opening.check_base(root / "game")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sandbox", type=Path, required=True)
    main(parser.parse_args().sandbox)
