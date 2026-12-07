"""B05c original Glimwood Tangle: forest forks and dormant light footprints.

GD02 and GD05 constrain local semantic landmarks, not coordinates. This
isolated geometry uses reviewed Kanto Outside slots; no copied map,
mushroom asset, lighting system, story flag, events, or live crossings.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7029, (65, 47)
RESERVATIONS = (
    (7006, "galar:swsh:stow_on_side", "Stow-on-Side", "C07"),
    (7029, "galar:swsh:glimwood_tangle", "Glimwood Tangle", "named_area"),
    (7007, "galar:swsh:ballonlea", "Ballonlea", "C08"),
)
ROLES = {".": (385, 0, 0), ",": (386, 0, 0), "P": (484, 0, 0),
         "B": (808, 15, 0), "#": (809, 15, 0), "X": (1668, 15, 0)}
LANDMARKS = {
    "stow_on_side": (20, 45), "lower_fork": (23, 31), "west_lane": (14, 27),
    "east_lane": (42, 27), "upper_rejoin": (37, 14), "ballonlea": (63, 8),
    "west_clearing": (8, 24), "east_clearing": (47, 24), "lower_clearing": (27, 38),
}
CAPS = {"stow_on_side": (20, 46), "ballonlea": (64, 8)}
LIGHT_SITES = {"west_clearing": (8, 23), "east_clearing": (47, 23), "lower_clearing": (27, 37)}
OPTIONAL = rectangle(5, 20, 10, 26) | rectangle(45, 20, 49, 26) | rectangle(25, 36, 31, 40)
CUT_ROW = 27
WEST_CUT = rectangle(11, CUT_ROW, 18, CUT_ROW)
EAST_CUT = rectangle(40, CUT_ROW, 44, CUT_ROW)


def reservations(registry, catalogue):
    entries = registry["maps"]
    for mid, key, name, code in RESERVATIONS:
        matches = [m for m in catalogue["maps"] if m["id"] == mid or m["key"] == key]
        check([k for k, row in entries.items() if row.get("id") == mid] == [key] and
              entries[key]["owner"] == "galar" and entries[key]["state"] == "reserved" and
              matches == [{"id": mid, "key": key, "name": name, "source_code": code,
                           "state": "reference_only"}], "forest corridor requires unique reference-only reservations")


def layout():
    w, h = SIZE
    rows = [["#" if 0 < x < w-1 and 0 < y < h-1 and (x+y) % 2 else "B"
             for x in range(w)] for y in range(h)]

    def paint(points, role):
        for x, y in points:
            check(0 < x < w-1 and 0 < y < h-1, "forest candidate cannot open the rim")
            rows[y][x] = "," if role == "." and (x+2*y) % 3 == 0 else role

    paint(rectangle(18, 32, 22, 45) | rectangle(17, 29, 43, 35) |
          rectangle(11, 13, 18, 32) | rectangle(11, 10, 40, 16) |
          rectangle(40, 18, 44, 33) | rectangle(32, 13, 44, 18) |
          rectangle(40, 10, 55, 13) | rectangle(51, 5, 63, 12) |
          OPTIONAL, ".")
    paint(rectangle(20, 31, 21, 45) | rectangle(14, 31, 42, 32) |
          rectangle(14, 13, 15, 31) | rectangle(14, 13, 43, 14) |
          rectangle(41, 14, 42, 31) | rectangle(41, 11, 56, 12) |
          rectangle(55, 8, 56, 11) | rectangle(55, 8, 63, 9), "P")
    paint(set(LIGHT_SITES.values()), "X")
    return ["".join(row) for row in rows]


def compile_forest(rows, proof):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= ROLES.keys() for row in rows),
          "unexpected forest grid or tile")
    xy = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[p] == "B" for p in CAPS.values()), "rim and forest crossings must stay sealed")
    check({p for p, role in xy.items() if role == "X"} == set(LIGHT_SITES.values()),
          "future light footprints must stay unique and inert")
    check(proof["palette_slot"] == 1 and proof["archive_sha256"] == AUTHOR_ARCHIVE_SHA and
          proof["receipt"]["atlas_sha256"] == OUTSIDE_SHA, "wrong recorded Kanto Outside source")
    flags = [0] * (max(tile for tile, _, _ in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "recorded Kanto tile role changed")
        flags[tile] = mask
    cells = [ROLES[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, cells, flags)
    check(dry == {p for p, role in xy.items() if not ROLES[role][1]},
          "expected floor lanes and tree rim disagree with Kanto masks")
    start, finish = LANDMARKS["stow_on_side"], LANDMARKS["ballonlea"]
    there, back = walk(start, dry), walk(finish, dry)
    check(set(there) == set(back) == dry and set(LANDMARKS.values()) <= dry and there[finish] == back[start],
          "one or more forest landings cannot be reached and revisited")
    check({p for p in dry if p[1] == CUT_ROW} == WEST_CUT | EAST_CUT and
          finish not in walk(start, dry - WEST_CUT - EAST_CUT), "unexpected third lane bypass")
    branches = {}
    for name, other in (("west", EAST_CUT), ("east", WEST_CUT)):
        via = dry - other
        forward, reverse = walk(start, via), walk(finish, via)
        check(finish in forward and start in reverse and forward[finish] == reverse[start],
              "each forest branch must be independently reversible")
        branches[name] = forward[finish]
    check(finish in walk(start, dry - OPTIONAL) and start in walk(finish, dry - OPTIONAL),
          "optional light clearings must not control forest travel")
    check(all(cap not in dry and abs(cap[0]-LANDMARKS[k][0]) + abs(cap[1]-LANDMARKS[k][1]) == 1
              for k, cap in (CAPS | LIGHT_SITES).items()), "named dry approach must face an inert footprint")
    raw = map_bytes(w, h, cells, 1)
    model = loads(raw)
    m = model.attrs
    check(model.name == "RPG::Map" and (m["@width"], m["@height"]) == SIZE and m["@tileset_id"] == 1 and
          m["@events"] == {} and m["@encounter_list"] == [] and not m["@autoplay_bgm"] and not m["@autoplay_bgs"] and
          table_values(m["@data"]) == ((3, w, h, 3), tuple(cells)), "exact three-layer forest round trip failed")
    return {"marker": "MAPID_GALAR_B05C_GLIMWOOD_SEALED_SOURCE_OK", "reference_map_id": MID,
            "size": SIZE, "connected_dry_cells": len(dry), "landmarks": len(LANDMARKS),
            "dry_steps_each_direction": there[finish], "steps_by_independent_branch": branches,
            "blocked_endpoints": len(CAPS), "dormant_unique_light_footprints": len(LIGHT_SITES),
            "light_art_or_runtime_proven": False, "new_ids": 0, "events": 0, "transfers": 0,
            "native": False, "installed": False, "map_sha256": sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), read("galar_route05_source_roles.json")

    def replace(self, point, role):
        x, y = point
        row = self.rows[y]
        self.rows[y] = row[:x] + role + row[x+1:]

    def test_forest_draft_exact_and_two_independent_routes(self):
        result = compile_forest(self.rows, self.proof)
        self.assertEqual(result, compile_forest(layout(), self.proof))
        self.assertEqual((result["blocked_endpoints"], result["dormant_unique_light_footprints"]), (2, 3))
        self.assertEqual(set(result["steps_by_independent_branch"]), {"west", "east"})
        self.assertFalse(result["light_art_or_runtime_proven"])
        self.assertEqual((result["events"], result["new_ids"], result["transfers"]), (0, 0, 0))

    def test_reject_open_connections_or_boundary(self):
        for p in (*CAPS.values(), (10, 0)):
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, "must stay sealed"):
                self.rows = layout()
                self.replace(p, "P")
                compile_forest(self.rows, self.proof)

    def test_reject_extra_land_route(self):
        self.replace((19, CUT_ROW), "P")
        with self.assertRaisesRegex(ValueError, "third lane"):
            compile_forest(self.rows, self.proof)

    def test_reject_light_footprint_move_or_replacement(self):
        self.replace(LIGHT_SITES["west_clearing"], "P")
        self.replace((7, 23), "X")
        with self.assertRaisesRegex(ValueError, "unique and inert"):
            compile_forest(self.rows, self.proof)

    def test_reject_drift_of_blocked_tree_slot(self):
        proof = deepcopy(self.proof)
        proof["roles"]["809"] = [0, 0, 0]
        with self.assertRaisesRegex(ValueError, "role changed"):
            compile_forest(self.rows, proof)

    def test_reject_reservation_alias_or_installable_identity(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:false_shortcut"] = {"id": MID, "owner": "galar", "state": "reserved"}
        with self.assertRaisesRegex(ValueError, "reference-only"):
            reservations(reg, cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_forest(layout(), read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
