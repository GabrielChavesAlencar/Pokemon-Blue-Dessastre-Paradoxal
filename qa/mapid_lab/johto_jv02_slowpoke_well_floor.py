"""Johto JV02: verify a floor inset in authenticated Slowpoke Well B1F source only."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_source as source
from build_johto_elm_lab_v1 import table_values
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from server.ruby_marshal import loads, text
from stage import serialize

AUTHOR_MAP = 91
QA_REFERENCE = 1013
MAP_REL = "Data/Map091.rxdata"
CAVES_REL = "Graphics/Tilesets/Caves.png"
CANDIDATES_REL = (
    "Data/MapInfos.rxdata", MAP_REL, "Data/Map090.rxdata", "Data/Map092.rxdata",
    "Data/Tilesets.rxdata", CAVES_REL,
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(blob):
    return sha256(blob).hexdigest()


def decode_exact_parts(cache):
    seven = Path(shutil.which("7z")).resolve(strict=True)
    archive = source.acquire(cache, fetch_exact_author_archive)
    reviewed = geometry.reviewed()
    selected = {k: reviewed[k] for k in CANDIDATES_REL}
    extracted = geometry.sevenzip_reader(seven, archive, [geometry.ROOT + "/" + p for p in selected])
    return geometry.checked_stream(extracted, selected)


def ground_slots(room):
    w, h, layers = table_values(room.attrs["@data"].data, 3)[0]
    need(layers == 3 and min(w, h) >= 10, "authenticated interior has no eligible shape")
    cells = table_values(room.attrs["@data"].data, 3)[1]
    count = w * h
    return w, h, cells, tuple(cells[k] for k in range(count) if not cells[k + count] and not cells[k + 2 * count])


def audit(parts):
    inv = json.loads((ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_text("utf8"))
    expected = [r for r in inv["maps"] if r["id"] == QA_REFERENCE]
    need(len(expected) == 1 and expected[0]["source_id"] == AUTHOR_MAP and
         expected[0]["title"] == "Slowpoke Well 1BF" and expected[0]["tileset"] == 22 and
         expected[0]["sha256"] == digest(parts[MAP_REL]), "reviewed original Johto identity drift")
    m0 = loads(parts[MAP_REL])
    meta = loads(parts["Data/MapInfos.rxdata"])
    palettes = loads(parts["Data/Tilesets.rxdata"])
    need(m0.name == "RPG::Map" and m0.attrs["@tileset_id"] == 22 and
         text(meta[AUTHOR_MAP].attrs["@name"]) == expected[0]["title"] and
         m0.attrs["@events"] == {}, "B1F original map or event inventory is not exact")
    palette = palettes[22]
    need(palette.name == "RPG::Tileset" and palette.attrs["@id"] == 22 and
         text(palette.attrs["@tileset_name"]) == "Caves", "not the pinned author Caves palette")
    signatures = tuple(zip(*(table_values(palette.attrs[field].data, 1)[1]
                             for field in ("@passages", "@priorities", "@terrain_tags")), strict=True))
    w, h, cells, used_floor = ground_slots(m0)
    count = w * h
    observed = Counter(used_floor)
    for rel in ("Data/Map090.rxdata", "Data/Map092.rxdata"):
        sibling = loads(parts[rel])
        need(sibling.name == "RPG::Map" and sibling.attrs["@tileset_id"] == 22, "adjacent author's palette changed")
        observed.update(ground_slots(sibling)[3])

    with Image.open(BytesIO(parts[CAVES_REL])) as img:
        need(img.format == "PNG" and img.width == 256 and 32 <= img.height <= 16000 and img.height % 32 == 0,
             "unexpected author Caves sheet geometry")
        atlas = img.convert("RGBA")
    max_tile = min(len(signatures), 384 + atlas.height // 32 * 8)
    swatches = {}
    for n, occurrences in observed.items():
        if 384 <= n < max_tile and occurrences >= 3 and signatures[n] == (0, 0, 0):
            row, col = divmod(n - 384, 8)
            swatch = atlas.crop((col * 32, row * 32, (col + 1) * 32, (row + 1) * 32)).tobytes()
            if swatch[3::4] == b"\xff" * 1024:
                swatches[n] = swatch

    def change_for(old):
        variants = []
        a = swatches[old]
        for n, b in swatches.items():
            if n == old:
                continue
            distance = sum(abs(a[k] - b[k]) for k in range(len(a)) if k % 4 != 3) / (32 * 32 * 3)
            different = sum(a[k:k + 4] != b[k:k + 4] for k in range(0, len(a), 4))
            if 4 <= distance <= 45 and different >= 200:
                # Prefer subtle, already-authored Caves ground, never a decorative
                # tile that merely looks traversable in a screenshot.
                variants.append((abs(distance - 15), abs(old - n), -observed[n], n, different))
        return min(variants) if variants else None

    change_options = {old: change_for(old) for old in swatches}

    def alone(k):
        return all(cells[k + z * count] == 0 for z in (1, 2))

    def walkable_dry(k):
        return alone(k) and cells[k] and signatures[cells[k]] == (0, 0, 0)

    candidates = []
    for dw, dh in ((3, 2), (2, 2), (2, 1)):
        for y in range(4, h - dh - 4):
            for x in range(4, w - dw - 4):
                old = cells[y * w + x]
                option = change_options.get(old)
                if option is None:
                    continue
                area = tuple((u, v) for v in range(y, y + dh) for u in range(x, x + dw))
                halo = tuple(v * w + u for v in range(y - 1, y + dh + 1) for u in range(x - 1, x + dw + 1))
                if (any(not walkable_dry(k) for k in halo) or
                        any(cells[v * w + u] != old for u, v in area)):
                    continue
                new = option[3]
                # A compact inset outside entrances, boundaries and overlays.
                # Score distance from edges first within each size, then color match.
                margin = min(x, y, w - x - dw, h - y - dh)
                candidates.append((-len(area), -margin, *option[:3], y, x, old, new, area, option[4]))
    observed_wall = Counter(cells)
    for rel in ("Data/Map090.rxdata", "Data/Map092.rxdata"):
        other = loads(parts[rel])
        observed_wall.update(table_values(other.attrs["@data"].data, 3)[1])
    wall_swatches = {}
    for slot, occurrences in observed_wall.items():
        if (384 <= slot < max_tile and occurrences >= 2 and
                signatures[slot][0] & 15 == 15 and signatures[slot][2] == 0):
            row, col = divmod(slot - 384, 8)
            b = atlas.crop((col * 32, row * 32, (col + 1) * 32, (row + 1) * 32)).tobytes()
            if sum(bool(a) for a in b[3::4]) >= 512:
                wall_swatches[slot] = b

    def wall_variant(old):
        a = wall_swatches[old]
        options = []
        for new, b in wall_swatches.items():
            if new == old or signatures[new] != signatures[old] or a[3::4] != b[3::4]:
                continue
            delta = [sum(abs(a[k + j] - b[k + j]) for j in range(3))
                     for k in range(0, len(a), 4) if a[k + 3]]
            differing = sum(bool(val) for val in delta)
            color = sum(delta) / (len(delta) * 3)
            if 3 <= color <= 45 and differing >= 160:
                options.append((abs(color - 15), abs(old - new), new, differing))
        return min(options) if options else None

    stone = {old: wall_variant(old) for old in wall_swatches}
    wall_candidates = []
    for z in (2, 1, 0):
        for y in range(4, h - 5):
            for x in range(4, w - 5):
                idx = y * w + x + z * count
                old = cells[idx]
                option = stone.get(old)
                if option is None:
                    continue
                for dx, dy in ((1, 0), (0, 1)):
                    plan = ((x, y), (x + dx, y + dy))
                    targets = tuple(v * w + u for u, v in plan)
                    if any(cells[k + z * count] != old or
                           any(cells[k + level * count] for level in range(z + 1, 3)) for k in targets):
                        continue
                    # The proposed patterns remain in the same solid-blocked
                    # layer of an existing authored wall, away from map edges.
                    wall_candidates.append((-z, *option[:2], y, x, old, option[2], plan, option[3]))
    print("JOHTO_JV02_FLOOR_WATCH " + json.dumps({
        "floor_swatches": len(swatches), "dry_insets": len(candidates),
        "blocked_wall_swatches": len(wall_swatches), "blocked_wall_pairs": len(wall_candidates),
    }, sort_keys=True), flush=True)
    if candidates:
        _, _, _, _, _, _, _, old, new, area, differing_on_one = min(candidates)
        layer, treatment = 0, "dry_floor_inset"
    else:
        need(wall_candidates, "no reviewed same-behavior floor or wall treatment; no edit authored")
        z, _, _, _, _, old, new, area, differing_on_one = min(wall_candidates)
        layer, treatment = -z, "interior_solid_wall_detail"
        swatches = wall_swatches
    needed = {y * w + x + layer * count for x, y in area}
    patch = list(cells)
    for i in needed:
        patch[i] = new
    revised = deepcopy(m0)
    revised.attrs["@data"].data = struct.pack("<5I", 3, w, h, 3, len(patch)) + struct.pack(f"<{len(patch)}H", *patch)
    blob = serialize(revised)
    got = loads(blob)
    got_cells = table_values(got.attrs["@data"].data, 3)[1]
    need({k for k, (a, b) in enumerate(zip(cells, got_cells, strict=True)) if a != b} == needed and
         all(signatures[a] == signatures[b] for a, b in zip(cells, got_cells, strict=True)) and
         all(v == got.attrs[k] for k, v in m0.attrs.items() if k != "@data"),
         "outside the planned ground area, traversal or nonvisual data changed")

    behavior = signatures[old]
    need(behavior == signatures[new] and
         (behavior == (0, 0, 0) if treatment == "dry_floor_inset" else
          behavior[0] & 15 == 15 and behavior[2] == 0) and
         old != new and digest(blob) != digest(parts[MAP_REL]), "no safe distinct visual delta")
    # In-memory before/after visual comparison on exact decoded atlas; do not
    # attach or export donor art, or claim the map was opened in RPG Maker.
    swatch_hash = digest(swatches[old] + swatches[new])
    return dict(authored_map=AUTHOR_MAP, qa_reference=QA_REFERENCE, kind="source_before_package",
                map_sha256=digest(parts[MAP_REL]), candidate_sha256=digest(blob),
                name="Slowpoke Well B1F", size=[w, h], palette=22,
                original_atlas_sha256=digest(parts[CAVES_REL]), same_behavior=list(signatures[old]),
                treatment=treatment, changed_cells=len(area), changed_xy=[list(x) for x in area],
                changes_by_layer=[len(area) if i == layer else 0 for i in range(3)],
                from_tile=old, to_tile=new, different_pixels=len(area) * differing_on_one,
                swatch_comparison_sha256=swatch_hash, metadata_unchanged=True, events_changed=0,
                maps_registered=0, files_exported=0, game_run=False, installer_changed=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True)
    a = p.parse_args()
    cache = a.cache.resolve(strict=True)
    tmp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("RUNNER_OS") == "Linux" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-johto-jv02-slowpoke-well-floor" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         cache.is_relative_to(tmp) and cache != tmp and not any(cache.iterdir()),
         "only the exact disposable hosted Linux input cache is supported")
    print("JOHTO_JV02_SLOWPOKE_WELL_B1F_VISUAL_SOURCE_OK " +
          json.dumps(audit(decode_exact_parts(cache)), sort_keys=True), flush=True)
