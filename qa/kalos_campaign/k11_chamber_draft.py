"""Detached K11 geometry; only plain data, never an RXDATA or product patch."""

from __future__ import annotations

import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
from kalos_opening_terrain import INDOOR  # noqa: E402
from server.ruby_marshal import loads, text  # noqa: E402

DESIGN = Path(__file__).with_name("k11_chamber_design.json")
BRIEF = ROOT / "docs/kalos/K11_CAMARA_ARMA_FINAL_BRIEF_AUTORAL.md"
PINS = ROOT / "qa/kalos_fossil_windows/windows_sources.json"
ROLE = "7"
SHEET = "Interior general"
MEMBERS = ("Data/Map007.rxdata", "Data/Tilesets.rxdata",
           "Graphics/Tilesets/Interior general.png")
EXPECTED = {
    "Data/Map007.rxdata": (11087, "eb0012c373fed06426a1efcf27cb9a20099b224cb9f590f646affede3c86f6cd"),
    "Data/Tilesets.rxdata": (138751, "580cf7c888cd318c7e87e595fd215ba09923306ecbf3abe103660c32e1d66c14"),
    "Graphics/Tilesets/Interior general.png": (134214, "4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"),
}
WALK = frozenset(".ASP")
ALL = WALK | frozenset("#LM")
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def distances(origin, walkable):
    queue = deque([origin])
    result = {origin: 0}
    while queue:
        x, y = position = queue.popleft()
        for dx, dy in DIRS:
            point = (x + dx, y + dy)
            if point in walkable and point not in result:
                result[point] = result[position] + 1
                queue.append(point)
    return result


def candidate(design):
    require(set(design) == {"classification", "role", "sheet", "grid"} and
            design["classification"] == "detached_blue_authorship_draft" and
            (design["role"], design["sheet"]) == (ROLE, SHEET),
            "only detached geometry with the known palette role is allowed")
    rows = design["grid"]
    require(len(rows) == 14 and all(isinstance(row, str) and len(row) == 17 for row in rows),
            "unexpected draft dimensions")
    points = {(x, y): symbol for y, row in enumerate(rows) for x, symbol in enumerate(row)}
    require(set(points.values()) == ALL, "unknown tile or a missing landmark type")
    only = {}
    for symbol, target in {"P": (8, 13), "S": (8, 12), "A": (8, 5), "L": (8, 4)}.items():
        require([p for p, value in points.items() if value == symbol] == [target],
                f"unexpected or repeated {symbol} (no extra links or encounter points)")
        only[symbol] = target
    walkable = {p for p, value in points.items() if value in WALK}
    edge = {p for p in walkable if p[0] in (0, 16) or p[1] in (0, 13)}
    require(edge == {only["P"]}, "extra exit or missing sole threshold")
    result = distances(only["S"], walkable)
    require(set(result) == walkable and len(result) == 64, "detached corridor has disconnected floor")
    require(result[only["A"]] == 7 and result[only["P"]] == 1, "path lengths no longer match the brief")
    require((only["A"][0], only["A"][1] - 1) == only["L"], "cannot face the encounter")
    blocked = {p for p, value in points.items() if value in "#LM"}
    require(not (blocked & set(result)), "passage intrudes on silhouette or encounter footprint")
    matrix = [
        [list(INDOOR["floor"] if (x, y) in walkable else INDOOR["trim"] if y == 0
              else INDOOR["wall"]) for x in range(17)]
        for y in range(14)
    ]
    return matrix, walkable, result


def pinned_members(root):
    declared = json.loads(PINS.read_text(encoding="utf-8"))["author_files"]
    require(all(tuple(declared[member]) == expected for member, expected in EXPECTED.items()),
            "unexpected source recipe pin")
    raw = {}
    for member, (length, digest) in EXPECTED.items():
        path = root / member
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root) and
                path.stat().st_size == length, f"missing or off-pin author member {member}")
        data = path.read_bytes()
        require(len(data) == length and sha256(data).hexdigest() == digest,
                f"unverified source bytes for {member}")
        raw[member] = data
    return raw


def table(raw, dimensions):
    require(getattr(raw, "name", None) == "Table" and len(raw.data) >= 20, "not an RMXP Table")
    dims, width, height, depth, count = struct.unpack_from("<5i", raw.data)
    require(dims == dimensions and min(width, height, depth, count) > 0 and
            count == width * height * depth and len(raw.data) == 20 + 2 * count,
            "invalid author table size or dimensions")
    return struct.unpack_from(f"<{count}H", raw.data, 20)


def verify_collision(root, matrix, expected_floor):
    # No fetch, file writes, event generation, play or save. Existing V21.1
    # donor compatibility is independently reviewed by the prior K01 lane.
    raw = pinned_members(root.resolve())
    donor = loads(raw[MEMBERS[0]])
    sheets = loads(raw[MEMBERS[1]])
    require(donor.name == "RPG::Map" and isinstance(sheets, list), "unexpected author root structures")
    index = donor.attrs["@tileset_id"]
    require(type(index) is int and 0 < index < len(sheets), "invalid interior donor palette index")
    sheet = sheets[index]
    require(sheet.name == "RPG::Tileset" and text(sheet.attrs["@tileset_name"]) == SHEET,
            "Map007 does not identify the approved indoor graphic")
    used = set(table(donor.attrs["@data"], 3))
    passage = table(sheet.attrs["@passages"], 1)
    priority = table(sheet.attrs["@priorities"], 1)
    png = raw[MEMBERS[2]]
    require(png[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "bad author PNG")
    width, height = struct.unpack_from(">II", png, 16)
    require(width == 256 and height > 0 and height % 32 == 0, "invalid 32px tile bounds")
    max_tile = 384 + (height // 32) * 8
    return verify_masks(matrix, expected_floor, used, passage, priority, max_tile)


def verify_masks(matrix, expected_floor, used, passage, priority, max_tile):
    actual = set()
    for y, row in enumerate(matrix):
        for x, (tile, empty_layer) in enumerate(row):
            require(empty_layer == 0 and tile in used and 384 <= tile < min(max_tile, len(passage), len(priority)),
                    f"unproven tile slot {tile} at {x},{y}")
            mask = passage[tile] & 15
            require(mask in (0, 15), f"directional tile {tile} is not approved in this draft")
            if mask == 0:
                require(priority[tile] == 0, f"floor tile {tile} has overlap priority")
                actual.add((x, y))
    require(actual == expected_floor, "authenticated Kanto mask disagrees with the conceptual draft")
    return len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-members-dir", type=Path)
    args = parser.parse_args()
    design = json.loads(DESIGN.read_text(encoding="utf-8"))
    require("\n".join(design["grid"]) in BRIEF.read_text(encoding="utf-8"),
            "brief and symbolic draft differ")
    matrix, walkable, route = candidate(design)
    print(f"KALOS_K11_CHAMBER_DRAFT_OK role={ROLE} layout=17x14 floor={len(walkable)} "
          f"approach={route[(8,5)]} return={route[(8,13)]} no_map_id_no_portal")
    if args.approved_members_dir:
        count = verify_collision(args.approved_members_dir, matrix, walkable)
        print(f"KALOS_K11_CHAMBER_AUTHENTIC_ROLE7_OK cells={count} scope=author_tables_only")
    else:
        print("KALOS_K11_CHAMBER_ROLE7_PENDING source_members_not_provided conceptual_only")


if __name__ == "__main__":
    main()
