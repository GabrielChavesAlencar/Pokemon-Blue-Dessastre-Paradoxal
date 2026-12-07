"""B04d: original sealed dry Motostoke Outskirts corridor, in memory only.

GD02 fixes the relationship Mine No. 2 -> Outskirts -> Motostoke. GD05 provides
visual references, not source geometry: the coordinates here are authored and
the two future entrances, bridge placeholder and scenic thresholds stay shut.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b04c_mine2_dry import reservations as previous_reservations
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, reachable, table_values
from galar_route05 import read

SIZE = (62, 36)
MID, KEY = 7028, "galar:swsh:motostoke_outskirts"
CITY, CITY_ID = "galar:swsh:motostoke", 7002
PALETTE_SHA = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
ROLE = {".": (385, 0, 0), "P": (484, 0, 0), "B": (808, 15, 0),
        "X": (1668, 15, 0), "W": (1072, 15, 6)}
MARKS = {"motostoke": (1, 21), "mine_2": (60, 10), "west_overlook": (9, 29),
         "west_cut": (23, 20), "ridge_turn": (29, 9), "east_cut": (39, 13),
         "shore_lookout": (50, 21)}
CAPS = {"motostoke": (0, 21), "mine_2": (61, 10),
        "ridge": (29, 7), "shore": (50, 22)}
BRIDGE = rectangle(44, 23, 46, 30)
WATER = rectangle(26, 23, 60, 33) - BRIDGE - {CAPS["shore"]}
NECKS = (rectangle(23, 19, 23, 22), rectangle(39, 12, 39, 15))
OPTIONAL = rectangle(7, 26, 13, 30) | rectangle(27, 8, 32, 11) | rectangle(47, 18, 53, 22)


def reservations(registry, catalogue):
    previous_reservations(registry, catalogue)
    index = registry["maps"]
    check([k for k, v in index.items() if v.get("id") == CITY_ID] == [CITY] and
          index[CITY]["owner"] == "galar" and index[CITY]["state"] == "reserved" and
          [row for row in catalogue["maps"] if row["key"] == CITY or row["id"] == CITY_ID] ==
          [{"id": CITY_ID, "key": CITY, "name": "Motostoke", "source_code": "C03", "state": "reference_only"}],
          "unique reserved Motostoke city identity is required")


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]

    def paint(points, token):
        for x, y in points:
            check(0 < x < w - 1 and 0 < y < h - 1, "layout would open map edge")
            rows[y][x] = token

    paint(rectangle(1, 17, 20, 25) | rectangle(16, 19, 28, 22) |
          rectangle(26, 12, 35, 22) | rectangle(33, 12, 44, 15) |
          rectangle(42, 7, 60, 17) | rectangle(7, 24, 13, 30) |
          rectangle(27, 8, 32, 13) | rectangle(47, 16, 53, 22), ".")
    paint(rectangle(1, 20, 28, 21) | rectangle(27, 13, 28, 21) |
          rectangle(27, 13, 51, 14) | rectangle(50, 10, 51, 14) |
          rectangle(50, 10, 60, 11) | rectangle(9, 24, 10, 29) |
          rectangle(29, 9, 30, 13) | rectangle(50, 16, 51, 21), "P")
    paint(WATER, "W")
    paint(BRIDGE | {CAPS["ridge"], CAPS["shore"]}, "X")
    return ["".join(row) for row in rows]


def compile_geometry(rows, proof):
    w, h = SIZE
    check(len(rows) == h and all(isinstance(r, str) and len(r) == w and set(r) <= ROLE.keys()
                                 for r in rows), "invalid Outskirts model")
    cells = {(x, y): cell for y, row in enumerate(rows) for x, cell in enumerate(row)}
    check(all(cells[p] in ("B", "X") for p in CAPS.values()) and all(
          token == "B" for (x, y), token in cells.items()
          if x in (0, w - 1) or y in (0, h - 1)), "approaches and edge must stay sealed")
    check({p for p, v in cells.items() if v == "W"} == WATER and
          all(cells[p] == "X" for p in BRIDGE), "water and unverified bridge must stay blocked")
    check(proof["palette_slot"] == 1 and proof["receipt"]["atlas_sha256"] == PALETTE_SHA,
          "wrong native Kanto Outside receipt")
    flags = [0] * (max(v[0] for v in ROLE.values()) + 1)
    for tile, mask, tag in ROLE.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "Kanto role signature changed")
        flags[tile] = mask
    tiles = [ROLE[token][0] for token in cells.values()] + [0] * (2 * w * h)
    dry = dry_cells(w, h, tiles, flags)
    check(dry == {p for p, token in cells.items() if ROLE[token][1] == 0},
          "unexpected accessible native tile")
    start, finish = MARKS["motostoke"], MARKS["mine_2"]
    check(set(MARKS.values()) <= dry and reachable(start, dry) == dry and start in reachable(finish, dry),
          "disconnected dry road or landmark")
    for neck in NECKS:
        x = next(iter(neck))[0]
        check({p for p in dry if p[0] == x} == neck and finish not in reachable(start, dry - neck),
              "unverified bypass around dry corridor bottleneck")
    check(finish in reachable(start, dry - OPTIONAL), "scenic detours must remain optional")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    attrs = parsed.attrs
    check(parsed.name == "RPG::Map" and (attrs["@width"], attrs["@height"]) == SIZE and
          attrs["@tileset_id"] == 1 and attrs["@events"] == {} and attrs["@encounter_list"] == [] and
          not attrs["@autoplay_bgm"] and not attrs["@autoplay_bgs"] and
          table_values(attrs["@data"]) == ((3, w, h, 3), tuple(tiles)),
          "sealed map failed exact RGSS three-layer round-trip")
    return {"marker": "MAPID_GALAR_B04D_OUTSKIRTS_SEALED_SOURCE_OK", "reference_map_id": MID,
            "size": list(SIZE), "dry": len(dry), "stationary_water": len(WATER),
            "blocked_bridge_cells": len(BRIDGE), "connected_landmarks": len(MARKS),
            "sealed_approaches": len(CAPS), "verified_dry_bottlenecks": len(NECKS),
            "new_ids": 0, "events": 0, "transfers": 0, "integrated": False, "native": False,
            "map_sha256": sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), read("galar_route05_source_roles.json")

    def alter(self, p, token):
        x, y = p
        rows = self.rows[:]
        rows[y] = rows[y][:x] + token + rows[y][x + 1:]
        return rows

    def test_deterministic_dry_candidate(self):
        report = compile_geometry(self.rows, self.proof)
        self.assertEqual(report, compile_geometry(layout(), self.proof))
        self.assertEqual((report["verified_dry_bottlenecks"], report["events"], report["transfers"]), (2, 0, 0))

    def test_reject_open_gate_or_outer_edge(self):
        for p in (*CAPS.values(), (11, 0)):
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "must stay sealed"):
                compile_geometry(self.alter(p, "P"), self.proof)

    def test_reject_fake_bridge_or_water_shortcut(self):
        for p in ((45, 23), (33, 23)):
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "bridge must stay blocked"):
                compile_geometry(self.alter(p, "P"), self.proof)

    def test_reject_bottleneck_bypass(self):
        with self.assertRaisesRegex(ValueError, "unverified bypass"):
            compile_geometry(self.alter((23, 18), "P"), self.proof)

    def test_reject_tile_that_changes_passage(self):
        altered = deepcopy(self.proof)
        altered["roles"]["1072"][0] = 0
        with self.assertRaisesRegex(ValueError, "role signature"):
            compile_geometry(self.rows, altered)

    def test_no_city_or_outskirts_alias(self):
        reg, candidate = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, candidate)
        for id_ in (CITY_ID, MID):
            clone = deepcopy(reg)
            clone["maps"]["galar:swsh:incorrect_alias"] = {"owner": "galar", "id": id_}
            with self.subTest(id_=id_), self.assertRaises(ValueError):
                reservations(clone, candidate)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_geometry(layout(), read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
