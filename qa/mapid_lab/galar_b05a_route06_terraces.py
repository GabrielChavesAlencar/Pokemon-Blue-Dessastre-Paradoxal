"""Original sealed R06 terrace study. No regional imports, actors, or doors.

GD02 and GD05 document the dry hills, stair approaches, fossil workstation,
and direction of progression. Grid coordinates are new and local to this
blueprint, not recovered coordinates or an activated route after Kabu.
"""
from collections import deque
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

SIZE = (70, 44)
MID = 7016
RESERVATIONS = (
    (7005, "galar:swsh:hammerlocke", "Hammerlocke", "C06"),
    (7016, "galar:swsh:route_06", "Rota 6", "R06"),
    (7006, "galar:swsh:stow_on_side", "Stow-on-Side", "C07"),
)
OUTSIDE_SHA = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
AUTHOR_ARCHIVE_SHA = "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
ROLES = {".": (385, 0, 0), "P": (484, 0, 0), "B": (808, 15, 0),
         "X": (1668, 15, 0), "W": (1072, 15, 6)}
MARKS = {
    "hammerlocke": (68, 34), "lower_approach": (46, 28), "middle_south": (46, 26),
    "middle_north": (19, 16), "upper_approach": (19, 14), "stow_on_side": (1, 9),
    "fossil_waiting": (32, 20), "upper_lookout": (35, 4), "lower_shelf": (20, 40),
}
CAPS = {"hammerlocke": (69, 34), "stow_on_side": (0, 9)}
LOWER_STAIR = rectangle(45, 27, 47, 27)
UPPER_STAIR = rectangle(18, 15, 20, 15)
SEPARATORS = ((27, LOWER_STAIR), (15, UPPER_STAIR))
FOSSIL_FOOTPRINT = (32, 19)
FOSSIL_ALCOVE = rectangle(28, 18, 35, 22)
LOOKOUT = rectangle(31, 3, 38, 7)
LOWER_SHELF = rectangle(8, 39, 28, 41)
POOL = rectangle(56, 35, 62, 37)
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def verify_ids(registry, catalogue):
    entries = registry["maps"]
    for id_, key, name, source in RESERVATIONS:
        candidates = [r for r in catalogue["maps"] if r["id"] == id_ or r["key"] == key]
        check([k for k, m in entries.items() if m.get("id") == id_] == [key] and
              entries[key]["state"] == "reserved" and entries[key]["owner"] == "galar" and
              candidates == [{"id": id_, "key": key, "name": name, "source_code": source,
                              "state": "reference_only"}],
              "expected unique reference-only Galar reservation")


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]

    def paint(cells, role):
        for x, y in cells:
            check(0 < x < w - 1 and 0 < y < h - 1, "authored terrain would touch sealed rim")
            rows[y][x] = role

    paint(rectangle(4, 28, 68, 38) | rectangle(12, 16, 57, 26) | rectangle(57, 18, 62, 24) |
          rectangle(1, 6, 39, 14) | LOWER_SHELF | LOOKOUT, ".")
    paint(rectangle(45, 33, 68, 34) | rectangle(45, 27, 47, 34) |
          rectangle(45, 20, 47, 27) | rectangle(18, 20, 46, 21) |
          rectangle(18, 14, 20, 21) | rectangle(1, 9, 19, 10) |
          rectangle(18, 9, 20, 15) | rectangle(34, 4, 35, 8), "P")
    paint(LOWER_STAIR | UPPER_STAIR, "P")
    paint(rectangle(7, 31, 14, 33) | rectangle(42, 17, 43, 19) |
          rectangle(24, 7, 29, 10) | {FOSSIL_FOOTPRINT}, "X")
    paint(POOL, "W")
    return ["".join(row) for row in rows]


def walk(start, dry):
    check(start in dry, "starting landmark not on a dry tile")
    steps, todo = {start: 0}, deque([start])
    while todo:
        x, y = pos = todo.popleft()
        for dx, dy in DIRS:
            nxt = (x + dx, y + dy)
            if nxt in dry and nxt not in steps:
                steps[nxt] = steps[pos] + 1
                todo.append(nxt)
    return steps


def compile_terraces(rows, proof):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= ROLES.keys() for row in rows),
          "invalid terrace grid")
    xy = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[at] == "B" for at in CAPS.values()), "city-facing caps and boundary must stay sealed")
    check(xy[FOSSIL_FOOTPRINT] == "X" and {at for at, role in xy.items() if role == "W"} == POOL,
          "fossil footprint or pond protection changed")
    check(proof["palette_slot"] == 1 and proof["archive_sha256"] == AUTHOR_ARCHIVE_SHA and
          proof["receipt"]["atlas_sha256"] == OUTSIDE_SHA, "wrong Kanto Outside observation")
    flags = [0] * (max(tile for tile, _, _ in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "native Kanto role signature changed")
        flags[tile] = mask
    tiles = [ROLES[role][0] for role in xy.values()] + [0] * (2 * w * h)
    dry = dry_cells(w, h, tiles, flags)
    check(dry == {pos for pos, role in xy.items() if ROLES[role][1] == 0},
          "native masks disagree with dry terrain")
    a, b = MARKS["hammerlocke"], MARKS["stow_on_side"]
    forward, reverse = walk(a, dry), walk(b, dry)
    check(set(forward) == set(reverse) == dry and set(MARKS.values()) <= dry and forward[b] == reverse[a],
          "one or more dry route landmarks are disconnected")
    for y, gap in SEPARATORS:
        check({p for p in dry if p[1] == y} == gap and
              b not in walk(a, dry-gap) and a not in walk(b, dry-gap),
              "unverified dry shortcut around a terrace stair")
    optional = FOSSIL_ALCOVE | LOOKOUT | LOWER_SHELF
    check(b in walk(a, dry-optional) and a in walk(b, dry-optional),
          "optional fossil area or scenic alcoves became mandatory")
    for name in CAPS:
        landing, cap = MARKS[name], CAPS[name]
        check(abs(landing[0] - cap[0]) + abs(landing[1] - cap[1]) == 1,
              "authored dry landing must face its closed cap")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    attrs = parsed.attrs
    check(parsed.name == "RPG::Map" and (attrs["@width"], attrs["@height"]) == SIZE and
          attrs["@tileset_id"] == 1 and attrs["@events"] == {} and attrs["@encounter_list"] == [] and
          not attrs["@autoplay_bgm"] and not attrs["@autoplay_bgs"] and
          table_values(attrs["@data"]) == ((3, w, h, 3), tuple(tiles)),
          "exact three-layer RMXP round-trip failed")
    return {"marker": "MAPID_GALAR_B05A_ROUTE06_TERRACES_OK", "reference_map_id": MID,
            "size": SIZE, "dry_tiles": len(dry), "dry_steps_each_direction": forward[b],
            "terraces": 3, "stair_approaches": [len(gap) for _, gap in SEPARATORS],
            "dry_landmarks": len(MARKS), "sealed_city_caps": len(CAPS),
            "ornamental_water_cells": len(POOL), "fossil_footprint_only": True,
            "requires_real_regional_progress_producer": True, "events": 0, "new_ids": 0,
            "transfers": 0, "installed": False, "native": False,
            "map_sha256": sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), read("galar_route05_source_roles.json")

    def alter(self, xy, tile):
        x, y = xy
        original = self.rows[y]
        self.rows[y] = original[:x] + tile + original[x+1:]

    def test_terraced_dry_geometry_roundtrips_deterministically(self):
        result = compile_terraces(self.rows, self.proof)
        self.assertEqual(result, compile_terraces(layout(), self.proof))
        self.assertEqual((result["terraces"], result["stair_approaches"]), (3, [3, 3]))
        self.assertEqual([result[k] for k in ("events", "transfers", "new_ids")], [0, 0, 0])
        self.assertGreater(result["dry_steps_each_direction"], 60)

    def test_cannot_open_either_city_cap_or_outer_rim(self):
        for xy in (*CAPS.values(), (11, 0)):
            with self.subTest(point=xy), self.assertRaisesRegex(ValueError, "stay sealed"):
                self.rows = layout()
                self.alter(xy, "P")
                compile_terraces(self.rows, self.proof)

    def test_cannot_create_a_back_stair(self):
        for xy in ((18, 27), (30, 15)):
            with self.subTest(point=xy), self.assertRaisesRegex(ValueError, "shortcut"):
                self.rows = layout()
                self.alter(xy, "P")
                compile_terraces(self.rows, self.proof)

    def test_cannot_convert_prop_or_pond_into_surrogate_terrain(self):
        for xy in (FOSSIL_FOOTPRINT, (57, 35)):
            with self.subTest(point=xy), self.assertRaisesRegex(ValueError, "protection"):
                self.rows = layout()
                self.alter(xy, "P")
                compile_terraces(self.rows, self.proof)

    def test_requires_exact_observed_collision_signature(self):
        changed = deepcopy(self.proof)
        changed["roles"]["1072"][0] = 0
        with self.assertRaisesRegex(ValueError, "role signature"):
            compile_terraces(self.rows, changed)

    def test_no_renumbering_or_early_route_activation(self):
        reg, candidate = read("extended_registry.json"), read("galar_lab_candidate.json")
        verify_ids(reg, candidate)
        reg["maps"]["galar:swsh:fake_route06_alias"] = {"owner": "galar", "id": MID, "state": "reserved"}
        with self.assertRaisesRegex(ValueError, "reference-only"):
            verify_ids(reg, candidate)


if __name__ == "__main__":
    verify_ids(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_terraces(layout(), read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
