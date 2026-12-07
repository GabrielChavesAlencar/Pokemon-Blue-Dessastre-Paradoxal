"""B06c dry Outer Spikemuth approach; not Route 9's snow or bay sectors.

GD02/GD05 distinguish the closed main shutter, Marnie's alternate approach
and the late Route 9 Tunnel. Local geometry is original on seeded Kanto Outside
roles. No actor, event, ride, encounter, live border or story advancement.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b06a_route07_sealed as route07
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7032, (66, 40)
R07_SHA = "f3420cc922ea614a42a1651c2af7edba05d9b34d0e729c7db9544f02207f0c9a"
IDENTITIES = (
    (7009, "galar:swsh:spikemuth", "Spikemuth", "C10"),
    (7030, "galar:swsh:route_9_tunnel", "Route 9 Tunnel", "named_area"),
    (7031, "galar:swsh:circhester_bay", "Circhester Bay", "named_area"),
    (7032, "galar:swsh:outer_spikemuth", "Outer Spikemuth", "named_area"),
)
ROLES = {".": (385, 0, 0), ",": (386, 0, 0), "P": (484, 0, 0), "B": (808, 15, 0),
         "X": (1668, 15, 0), "W": (1072, 15, 6)}
CAPS = {"bay": (0, 29), "main_shutter": (65, 17), "marnie_approach": (65, 25),
        "late_tunnel": (45, 0)}
MARKS = {"bay": (1, 29), "beach": (13, 33), "junction": (30, 23),
         "upper_bank": (40, 18), "main_shutter": (64, 17), "marnie_approach": (64, 25),
         "late_tunnel": (45, 1), "side_lane": (53, 26), "north_trail": (45, 12)}
WATER = rectangle(1, 35, 29, 38) | rectangle(1, 22, 8, 24)
DIVIDER = rectangle(47, 20, 64, 23)
MAIN_CUT = rectangle(60, 15, 60, 19)
SIDE_CUT = rectangle(60, 24, 60, 28)
TUNNEL_CUT = rectangle(44, 11, 46, 11)
ROCK = rectangle(15, 26, 17, 28) | rectangle(35, 30, 39, 31)


def reservations(reg, cat):
    route07.validate_reservations(reg, cat)
    entries = reg["maps"]
    for i, key, name, source in IDENTITIES:
        check([k for k, v in entries.items() if v.get("id") == i] == [key] and
              entries[key]["owner"] == "galar" and entries[key]["state"] == "reserved" and
              [m for m in cat["maps"] if m["id"] == i or m["key"] == key] ==
              [{"id": i, "key": key, "name": name, "source_code": source, "state": "reference_only"}],
              "requires exact reference-only coast, bay, city and tunnel reservations")


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]

    def paint(points, role):
        for x, y in points:
            check(0 < x < w-1 and 0 < y < h-1, "authored route may not touch closed outer rim")
            rows[y][x] = "," if role == "." and (x+2*y) % 3 == 0 else role

    paint(rectangle(1, 25, 24, 34) | rectangle(20, 16, 46, 32) |
          rectangle(44, 15, 64, 19) | rectangle(44, 24, 64, 28) |
          rectangle(44, 1, 46, 17), ".")
    paint(rectangle(1, 29, 31, 30) | rectangle(29, 22, 31, 30) |
          rectangle(30, 22, 44, 23) | rectangle(43, 16, 45, 27) |
          rectangle(44, 17, 64, 18) | rectangle(44, 25, 64, 26) |
          rectangle(45, 1, 46, 17), "P")
    paint(DIVIDER | ROCK, "X")
    paint(WATER, "W")
    return ["".join(line) for line in rows]


def compile_approach(rows, proof, prior_rows):
    w, h = SIZE
    check(len(rows) == h and all(len(line) == w and set(line) <= ROLES.keys() for line in rows),
          "invalid authored coast grid")
    xy = {(x, y): role for y, line in enumerate(rows) for x, role in enumerate(line)}
    check(all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[p] == "B" for p in CAPS.values()), "the four coast thresholds and rim must stay sealed")
    check({p for p, role in xy.items() if role == "X"} == DIVIDER | ROCK,
          "closed shutter lane and alternate approach must stay separate")
    check({p for p, role in xy.items() if role == "W"} == WATER, "shoreline is stationary water, not a shortcut")
    check(proof["palette_slot"] == 1 and proof["archive_sha256"] == AUTHOR_ARCHIVE_SHA and
          proof["receipt"]["atlas_sha256"] == OUTSIDE_SHA, "wrong recorded Kanto Outside source")
    flags = [0] * (max(tile for tile, _, _ in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "recorded native Kanto role changed")
        flags[tile] = mask
    tiles = [ROLES[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    check(dry == {p for p, role in xy.items() if ROLES[role][1] == 0} and not (WATER & dry),
          "native masks contradict dry land and water closure")
    start = MARKS["bay"]
    there = walk(start, dry)
    check(set(there) == dry and set(MARKS.values()) <= dry, "one or more dry landmarks disconnected")
    items = (("main_shutter", MAIN_CUT), ("marnie_approach", SIDE_CUT), ("late_tunnel", TUNNEL_CUT))
    steps = {}
    for name, collar in items:
        goal = MARKS[name]
        related = walk(start, dry - collar)
        check(collar <= dry and goal not in related and
              all(MARKS[other] in related for other, _ in items if other != name),
              "the three separate dry approaches may not bypass or require one another")
        check(there[goal] == walk(goal, dry)[start], "dry approach return path differs")
        steps[name] = there[goal]
    check(all(cap not in dry and abs(cap[0]-MARKS[name][0]) + abs(cap[1]-MARKS[name][1]) == 1
              for name, cap in CAPS.items()), "expected a dry standing point against each closed threshold")

    earlier = route07.compile_route(prior_rows, proof)
    earlier_cap = route07.CAPS["tunnel"]
    check(earlier["map_sha256"] == R07_SHA and earlier["events"] == earlier["transfers"] == 0 and
          prior_rows[earlier_cap[1]][earlier_cap[0]] == "B",
          "the far Route 7 tunnel approach must remain exact and closed")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"]) == SIZE and a["@tileset_id"] == 1 and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "exact three-layer coast map round trip failed")
    return {"marker": "MAPID_GALAR_B06C_OUTER_SPIKEMUTH_SEALED_SOURCE_OK", "reference_map_id": MID,
            "size": SIZE, "connected_dry_tiles": len(dry), "dry_landmarks": len(MARKS),
            "steps_from_bay_landing_each_direction": steps, "blocked_thresholds": len(CAPS),
            "stationary_water_tiles": len(WATER), "city_frontages_separated": True,
            "route07_tunnel_cap_unchanged": True, "tunnel_interior_mapped": False, "water_mode_proven": False,
            "marnie_or_piers_events_proven": False, "new_ids": 0, "events": 0, "transfers": 0,
            "native": False, "installed": False, "map_sha256": sha256(raw).hexdigest()}


def change(rows, at, tile):
    x, y = at
    row = rows[y]
    rows[y] = row[:x] + tile + row[x+1:]


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof, self.prior = layout(), read("galar_route05_source_roles.json"), route07.layout()

    def test_deterministic_three_independent_dry_approaches(self):
        r = compile_approach(self.rows, self.proof, self.prior)
        self.assertEqual(r, compile_approach(layout(), self.proof, route07.layout()))
        self.assertEqual(len(r["steps_from_bay_landing_each_direction"]), 3)
        self.assertTrue(r["city_frontages_separated"])
        self.assertEqual((r["blocked_thresholds"], r["events"], r["transfers"]), (4, 0, 0))

    def test_refuse_opening_either_city_border_tunnel_or_bay_early(self):
        for p in CAPS.values():
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, "must stay sealed"):
                self.rows = layout()
                change(self.rows, p, "P")
                compile_approach(self.rows, self.proof, self.prior)

    def test_refuse_city_lane_collapse_or_water_detour(self):
        for p, issue in (((52, 22), "must stay separate"), ((16, 35), "stationary water")):
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, issue):
                self.rows = layout()
                change(self.rows, p, "P")
                compile_approach(self.rows, self.proof, self.prior)

    def test_preserve_exact_far_tunnel_side(self):
        at = route07.MARKS["west_verge"]
        x, y = at
        change(self.prior, at, "," if self.prior[y][x] != "," else "P")
        with self.assertRaisesRegex(ValueError, "far Route 7"):
            compile_approach(self.rows, self.proof, self.prior)

    def test_refuse_forcing_water_passthrough_in_palette(self):
        bad = deepcopy(self.proof)
        bad["roles"]["1072"][0] = 0
        with self.assertRaisesRegex(ValueError, "native Kanto role"):
            compile_approach(self.rows, bad, self.prior)

    def test_refuse_bay_or_city_early_activation(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:circhester_bay"]["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "reference-only coast"):
            reservations(reg, cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_approach(layout(), read("galar_route05_source_roles.json"), route07.layout()), sort_keys=True))
    unittest.main(verbosity=2)
