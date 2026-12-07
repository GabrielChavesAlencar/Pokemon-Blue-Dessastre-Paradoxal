"""Render a protected Elm lab floor rehearsal using the pinned native Inside atlas.

Uses the reviewed 20x16 blueprint, not the integrated installer map. Nothing
is written/uploaded, and this fixture does not create events or a game map.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]

from build_johto_elm_lab_v1 import (APPROACH, WIDTH, HEIGHT, blueprint, decode_png,
                                   encode_png, extend_table, table_values, tile)
from johto_visual_only_contract import JV01, compare, tile_signatures
from server.ruby_marshal import RubyData, RubyObject, loads, text

PALETTE_GIT_BLOB = "15ecd8990c28b95835d3dbb9a0e62eb25a0dd8cc"
ATLAS_SHA256 = "cee6ae0ac8a852a0092a6f4107c92e406ff9a2001679739c7fe2210d1906c333"
FLOOR = tile(85, 2)
ACCENT = frozenset((x, y) for x in (9, 10, 11) for y in (9, 10))
PROTECTED = frozenset((*JV01[1074], *APPROACH, (7, 6), (10, 6), (13, 6)))
CROP = 6, 7, 14, 12


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read_inputs(atlas_path, palette_path):
    atlas, data = atlas_path.read_bytes(), palette_path.read_bytes()
    need(sha256(atlas).hexdigest() == ATLAS_SHA256, "native Inside atlas hash differs")
    need(sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest() ==
         PALETTE_GIT_BLOB, "native Tilesets Git blob differs")
    palettes = loads(data)
    ids = [i for i, entry in enumerate(palettes)
           if getattr(entry, "name", None) == "RPG::Tileset" and
           text(entry.attrs.get("@tileset_name", b"")) == "Inside"]
    need(len(ids) == 1, "expected one native Inside palette")
    signatures = tile_signatures(palettes, ids[0])
    width, height, rows = decode_png(atlas, expected_width=256)
    need(width == 256 and height == 618 * 32, "unexpected dimensions")
    return ids[0], palettes, signatures, rows


def pixels(rows, slot):
    ry, rx = divmod(slot - 384, 8)
    return b"".join(r[rx * 128:(rx + 1) * 128] for r in rows[ry * 32:(ry + 1) * 32])


def mean_rgb_distance(a, b):
    return sum(abs(x - y) for i, (x, y) in enumerate(zip(a, b)) if i % 4 != 3) / (32 * 32 * 3)


def alternative(signatures, rows):
    original = pixels(rows, FLOOR)
    opaque = lambda raw: len(raw) == 4096 and raw[3::4] == b"\xff" * 1024
    need(opaque(original) and signatures[FLOOR][0] & 15 == 0, "base floor is not opaque and walkable")
    # Only visually compatible material near the original floor in this sheet.
    options = []
    for row in range(79, 92):
        for col in range(8):
            slot = tile(row, col)
            if slot == FLOOR or signatures[slot] != signatures[FLOOR]:
                continue
            replacement = pixels(rows, slot)
            if not opaque(replacement):
                continue
            delta = mean_rgb_distance(original, replacement)
            if 4 <= delta <= 50:
                options.append((abs(delta - 18), abs(row - 85), slot))
    need(options, "no verified opaque nearby floor accent; no edit generated")
    return min(options)[2]


def preview(tileset_id, palettes, signatures, rows):
    passage = palettes[tileset_id].attrs["@passages"].data
    _, flags = table_values(extend_table(passage, ball_flag=15), 1)
    raw, _ = blueprint(flags)
    shape, existing = table_values(raw, 3)
    updated = list(existing)
    chosen = alternative(signatures, rows)
    need(not ACCENT & PROTECTED, "accent touches protected coordinates")
    for x, y in ACCENT:
        index = y * WIDTH + x
        need(existing[index] == FLOOR and existing[index + WIDTH * HEIGHT] == 0 and
             existing[index + 2 * WIDTH * HEIGHT] == 0, "accent collides with lab furniture")
        updated[index] = chosen
    # Events belong to the integrated map, not this fixture. Protect their
    # reviewed positions instead. The fixture never serializes a game map.
    def obj(grid):
        return RubyObject("RPG::Map", {
            "@tileset_id": tileset_id, "@width": WIDTH, "@height": HEIGHT, "@events": {},
            "@data": RubyData("Table", struct.pack("<5I", 3, *shape, len(grid)) +
                              struct.pack(f"<{len(grid)}H", *grid)),
        })

    receipt = compare(obj(existing), obj(updated), PROTECTED, palettes=palettes)
    need(receipt["changed_cells"] == 6 and receipt["changed_tiles_by_layer"] == [6, 0, 0],
         "accent changed a non-target layer")
    # Render the floor approach only, in memory. Every changed pixel must be
    # in its own planned cell; underlying tilesheets aren't exposed.
    x0, y0, x1, y1 = CROP
    def render(grid):
        out = []
        for y in range(y0, y1):
            art = [pixels(rows, grid[y * WIDTH + x]) for x in range(x0, x1)]
            need(all(len(t) == 4096 for t in art), "missing crop tile")
            for iy in range(32):
                out.append(b"".join(t[128 * iy:128 * (iy + 1)] for t in art))
        return out
    old, new = render(existing), render(updated)
    changed = set()
    for py, (a, b) in enumerate(zip(old, new)):
        for px in range((x1 - x0) * 32):
            if a[px * 4:(px + 1) * 4] != b[px * 4:(px + 1) * 4]:
                changed.add((x0 + px // 32, y0 + py // 32))
    need(changed == ACCENT, "render differs outside the accent or is visually identical")
    pw = (x1 - x0) * 32
    strip = encode_png(2 * pw, [a + b for a, b in zip(old, new)])
    sw, sh, restored = decode_png(strip, expected_width=2 * pw)
    need(restored == [a + b for a, b in zip(old, new)], "PNG round-trip changed visuals")
    return {**receipt, "baseline_kind": "authored_blueprint_fixture_not_map1074",
            "before_slot": FLOOR, "after_slot": chosen, "render_size": [sw, sh],
            "render_sha256": sha256(strip).hexdigest(), "map_id_allocated": False,
            "installed_map_changed": False, "file_written": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("atlas", type=Path)
    p.add_argument("palette", type=Path)
    a = p.parse_args()
    report = preview(*read_inputs(a.atlas, a.palette))
    print("JOHTO_JV01_ELM_FLOOR_RENDER_OK " + json.dumps(report, sort_keys=True))
