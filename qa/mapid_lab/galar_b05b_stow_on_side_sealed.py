"""B05b: original Stow-on-Side exterior, separate from world links and actors.

GD02/GD05 document the market, dry ridge, historic mural, one gym for both
variants and the R06/Glimwood branches. These are authored local coordinates,
not official geometry. No story flag, mural interaction, or stadium entry.
"""
from hashlib import sha256
import json
import unittest
from copy import deepcopy

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7006, (64, 46)
RESERVATIONS = (
    (7006, "galar:swsh:stow_on_side", "Stow-on-Side", "C07"),
    (7016, "galar:swsh:route_06", "Rota 6", "R06"),
    (7029, "galar:swsh:glimwood_tangle", "Glimwood Tangle", "named_area"),
)
ROLES = {".": (385, 0, 0), "P": (484, 0, 0), "B": (808, 15, 0),
         "X": (1668, 15, 0)}
LANDMARKS = {
    "route_06": (62, 30), "market": (18, 31), "rest_plaza": (32, 30),
    "stadium_court": (48, 20), "mural_steps_base": (32, 16),
    "mural_steps_top": (32, 14), "mural_view": (37, 7),
    "upper_overlook": (26, 10), "glimwood": (11, 1),
}
CAPS = {"route_06": (63, 30), "glimwood": (11, 0),
        "stadium_court": (48, 19), "mural_view": (37, 6)}
STAIR = rectangle(31, 15, 33, 15)
MARKET = rectangle(14, 28, 17, 28) | rectangle(20, 33, 23, 33)
STADIUM = rectangle(46, 17, 54, 19)
MURAL = rectangle(34, 5, 40, 6)


def reservations(registry, catalogue):
    entries = registry["maps"]
    for mid, key, name, kind in RESERVATIONS:
        matches = [r for r in catalogue["maps"] if r["id"] == mid or r["key"] == key]
        check([k for k, value in entries.items() if value.get("id") == mid] == [key] and
              entries[key]["owner"] == "galar" and entries[key]["state"] == "reserved" and
              matches == [{"id": mid, "key": key, "name": name, "source_code": kind,
                           "state": "reference_only"}], "requires exact reference-only location reservations")


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]

    def paint(points, role):
        for x, y in points:
            check(0 < x < w - 1 and 0 < y < h - 1, "draft cannot change the sealed rim")
            rows[y][x] = role

    # Forecourt branches from the lower market; the forest corridor stays
    # alongside the hill rather than passing through the mural plateau.
    paint(rectangle(4, 22, 62, 38) | rectangle(40, 19, 54, 27) |
          rectangle(29, 16, 36, 24) | rectangle(23, 5, 48, 14) |
          rectangle(10, 1, 12, 23), ".")
    paint(rectangle(11, 30, 62, 31) | rectangle(10, 1, 12, 31) |
          rectangle(31, 12, 33, 31) | rectangle(31, 11, 38, 12) |
          rectangle(37, 7, 38, 11) | rectangle(47, 20, 49, 30), "P")
    paint(STAIR, "P")
    paint(MARKET | STADIUM | MURAL | {CAPS["stadium_court"], CAPS["mural_view"]}, "X")
    return ["".join(row) for row in rows]


def compile_exterior(rows, proof):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= ROLES.keys() for row in rows),
          "invalid city model")
    visible = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(role == "B" for (x, y), role in visible.items()
              if x in (0, w-1) or y in (0, h-1)), "border and regional approaches must stay sealed")
    blocked_props = MARKET | STADIUM | MURAL
    check(all(visible[p] == "X" for p in blocked_props) and
          {p for p, role in visible.items() if role == "X"} == blocked_props,
          "market, single stadium and mural must remain inert scenery")
    check(proof["palette_slot"] == 1 and proof["archive_sha256"] == AUTHOR_ARCHIVE_SHA and
          proof["receipt"]["atlas_sha256"] == OUTSIDE_SHA, "wrong recorded Kanto Outside source")
    flags = [0] * (max(t for t, _, _ in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "expected unchanged Kanto tile signature")
        flags[tile] = mask
    tiles = [ROLES[role][0] for role in visible.values()] + [0] * (2 * w * h)
    dry = dry_cells(w, h, tiles, flags)
    check(dry == {p for p, role in visible.items() if not ROLES[role][1]},
          "native collision and draft walkable tiles disagree")
    start, mural, forest = (LANDMARKS[k] for k in ("route_06", "mural_view", "glimwood"))
    ways = walk(start, dry)
    check(set(ways) == dry and set(LANDMARKS.values()) <= dry, "disconnected dry city landmark")
    cut = walk(start, dry - STAIR)
    check(mural not in cut and forest in cut and LANDMARKS["stadium_court"] in cut and STAIR <= dry,
          "mural stair may not be bypassed or required by the forest/stadium approach")
    check({p for p in dry if p[1] == 15} == STAIR | rectangle(10, 15, 12, 15),
          "unreviewed dry opening at the terrace divider")
    check(all(dst not in dry and abs(dst[0] - LANDMARKS[name][0]) +
              abs(dst[1] - LANDMARKS[name][1]) == 1 for name, dst in CAPS.items()),
          "each reviewed facing landmark must have an adjacent blocked cap")
    check(ways[mural] == walk(mural, dry)[start] and ways[forest] == walk(forest, dry)[start],
          "dry return path changed")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"]) == SIZE and a["@tileset_id"] == 1 and
          a["@events"] == {} and a["@encounter_list"] == [] and
          not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)),
          "exact three-layer native-format round trip failed")
    return {"marker": "MAPID_GALAR_B05B_STOW_EXTERIOR_SOURCE_OK", "reference_map_id": MID,
            "size": SIZE, "connected_dry_tiles": len(dry), "dry_landmarks": len(LANDMARKS),
            "steps_from_route06_each_direction": {k: ways[LANDMARKS[k]]
                                                   for k in ("market", "stadium_court", "mural_view", "glimwood")},
            "separate_dry_forest_approach": True, "mural_stair_width": len(STAIR),
            "stadium_facades": 1, "sealed_approaches": len(CAPS),
            "market_stall_tiles": len(MARKET), "mural_tiles": len(MURAL),
            "story_producers_activated": False, "new_ids": 0, "events": 0, "transfers": 0,
            "native": False, "installed": False, "map_sha256": sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), read("galar_route05_source_roles.json")

    def alter(self, coord, role):
        x, y = coord
        row = self.rows[y]
        self.rows[y] = row[:x] + role + row[x+1:]

    def test_reproducible_city_and_independent_forest_approach(self):
        result = compile_exterior(self.rows, self.proof)
        self.assertEqual(result, compile_exterior(layout(), self.proof))
        self.assertEqual((result["mural_stair_width"], result["stadium_facades"], result["events"]), (3, 1, 0))
        self.assertTrue(result["separate_dry_forest_approach"])
        self.assertFalse(result["story_producers_activated"])

    def test_refuse_external_door_or_rim(self):
        for coordinate in (CAPS["route_06"], CAPS["glimwood"], (1, 45)):
            with self.subTest(point=coordinate), self.assertRaisesRegex(ValueError, "must stay sealed"):
                self.rows = layout()
                self.alter(coordinate, "P")
                compile_exterior(self.rows, self.proof)

    def test_refuse_mural_back_stair(self):
        self.alter((34, 15), "P")
        with self.assertRaisesRegex(ValueError, "may not be bypassed"):
            compile_exterior(self.rows, self.proof)

    def test_refuse_active_mural_or_stadium_cap(self):
        for name in ("mural_view", "stadium_court"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "remain inert"):
                self.rows = layout()
                self.alter(CAPS[name], "P")
                compile_exterior(self.rows, self.proof)

    def test_reject_native_role_change(self):
        changed = deepcopy(self.proof)
        changed["roles"]["1668"][0] = 0
        with self.assertRaisesRegex(ValueError, "tile signature"):
            compile_exterior(self.rows, changed)

    def test_reject_alias_or_early_activation(self):
        reg, catalogue = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, catalogue)
        reg["maps"]["galar:swsh:alternate_stadium_as_town"] = {"id": MID, "owner": "galar", "state": "reserved"}
        with self.assertRaisesRegex(ValueError, "reference-only"):
            reservations(reg, catalogue)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_exterior(layout(), read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
