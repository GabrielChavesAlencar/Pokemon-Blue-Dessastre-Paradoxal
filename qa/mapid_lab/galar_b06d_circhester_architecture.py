"""B06d Circhester dry architectural footprint (GD02/GD05, Kanto Outside).

This is not the completed snowy exterior.  No snow or hot-spring mechanic,
Hotel Ionia interior, stadium variant, Route 8/9 transfer or story is modeled.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b06a_route07_sealed as route07
import galar_b06b_route08_ruins as route08
import galar_b06c_outer_spikemuth_sealed as outer
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7008, (66, 45)
R08_SHA = "8e0843460696e8dde52763b4e846cb3db133aa39cb79f506e82036d9964b0362"
OUTER_SHA = "f1bfc50b91861879b15707af177d22f3a040ec41413a5a0a98411ebe28724d96"
IDENTITIES = ((7008, "circhester", "Circhester", "C09"), (7019, "route_09", "Rota 9", "R09"))
ROLES = {"B": (808, 15, 0), "X": (1668, 15, 0), "W": (1072, 15, 6),
         ".": (385, 0, 0), ",": (386, 0, 0), "P": (484, 0, 0)}
CAPS = {"steamdrift": (0, 28), "route09": (65, 41), "hotel": (9, 10), "stadium": (30, 5)}
MARKS = {"steamdrift": (1, 28), "route09": (64, 41), "hotel": (9, 11), "stadium": (30, 6),
         "south_plaza": (30, 28), "north_plaza": (30, 16),
         "pool_west": (23, 22), "pool_east": (37, 22), "stadium_approach": (30, 12)}
WATER = rectangle(24, 17, 36, 26)
HOTEL = rectangle(4, 6, 14, 10)
STADIUM = rectangle(24, 2, 36, 5)
CUT_WEST, CUT_EAST = rectangle(19, 22, 23, 22), rectangle(37, 22, 41, 22)


def reservations(reg, cat):
    route08.reservations(reg, cat)
    outer.reservations(reg, cat)
    for mid, local, name, code in IDENTITIES:
        key = "galar:swsh:" + local
        check([k for k, v in reg["maps"].items() if v.get("id") == mid] == [key] and
              reg["maps"][key]["owner"] == "galar" and reg["maps"][key]["state"] == "reserved" and
              [m for m in cat["maps"] if m["id"] == mid or m["key"] == key] ==
              [{"id": mid, "key": key, "name": name, "source_code": code, "state": "reference_only"}],
              "requires exact reference-only Circhester and Route 9 reservations")


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]
    floor = (rectangle(19, 14, 41, 29) | rectangle(1, 27, 19, 29) |
             rectangle(5, 11, 22, 16) | rectangle(27, 6, 33, 14) |
             rectangle(29, 28, 33, 42) | rectangle(31, 40, 64, 42))
    for x, y in floor:
        rows[y][x] = "." if (x+y) % 2 else ","
    for x, y in (rectangle(29, 6, 31, 16) | rectangle(1, 28, 23, 28) |
                 rectangle(30, 27, 32, 41) | rectangle(31, 41, 64, 41) |
                 rectangle(9, 11, 10, 15) | rectangle(9, 15, 28, 16)):
        check((x, y) in floor, "plaza paving may not invent an approach")
        rows[y][x] = "P"
    for x, y in HOTEL | STADIUM:
        rows[y][x] = "X"
    for x, y in WATER:
        rows[y][x] = "W"
    return ["".join(r) for r in rows]


def compile_plaza(rows, proof, ruins_rows, outer_rows, route07_rows):
    w, h = SIZE
    check(len(rows) == h and all(len(r) == w and set(r) <= ROLES.keys() for r in rows),
          "invalid architectural grid")
    xy = {(x, y): tile for y, row in enumerate(rows) for x, tile in enumerate(row)}
    check(all(tile == "B" for (x, y), tile in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[CAPS[k]] == "X" for k in ("hotel", "stadium")),
          "city road, hotel and single stadium façades must stay capped")
    check({p for p, role in xy.items() if role == "X"} == HOTEL | STADIUM,
          "one shared stadium footprint and one hotel frontage are required")
    check({p for p, role in xy.items() if role == "W"} == WATER,
          "closed thermal pool must not gain a traversal")
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "wrong verified Kanto Outside palette")
    flags = [0] * (max(role[0] for role in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "verified Kanto native role changed")
        flags[tile] = mask
    tiles = [ROLES[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    check(dry == {p for p, role in xy.items() if not ROLES[role][1]}, "wrong native dry masks")
    start, goal = MARKS["south_plaza"], MARKS["north_plaza"]
    there = walk(start, dry)
    check(set(there) == dry and set(MARKS.values()) <= dry, "the dry plaza must be connected")
    steps = {}
    check(CUT_WEST | CUT_EAST <= dry and goal not in walk(start, dry-CUT_WEST-CUT_EAST),
          "the thermal pool cannot be bypassed by a third crossing")
    for name, cut in (("west", CUT_EAST), ("east", CUT_WEST)):
        dry_side = dry - cut
        a, b = walk(start, dry_side), walk(goal, dry_side)
        check(goal in a and start in b and a[goal] == b[start], "pool flanks must work both ways")
        steps[name] = a[goal]
    check(all(p not in dry and sum(abs(a-b) for a, b in zip(p, MARKS[k])) == 1 for k, p in CAPS.items()),
          "each of the four caps must have an adjacent dry standing point")
    prior_r08 = route08.compile_ruins(ruins_rows, proof, route07_rows)
    prior_outer = outer.compile_approach(outer_rows, proof, route07_rows)
    check(prior_r08["map_sha256"] == R08_SHA and not prior_r08["snow_or_direct_circhester_crossing"] and
          prior_outer["map_sha256"] == OUTER_SHA and not prior_outer["water_mode_proven"] and
          prior_r08["events"] == prior_r08["transfers"] == prior_outer["events"] == prior_outer["transfers"] == 0,
          "exact prior R08 and far R09 closed geometry must be preserved")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"], a["@tileset_id"]) == (w, h, 1) and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "plaza three-layer round trip failed")
    return {"marker": "MAPID_GALAR_B06D_CIRCHESTER_ARCHITECTURE_SOURCE_OK", "reference_map_id": MID,
            "size": SIZE, "dry": len(dry), "landmarks": len(MARKS), "sealed": len(CAPS), "thermal_pool": len(WATER),
            "plaza_pool_flank_steps_each_way": steps,
            "steps_from_south_plaza": {k: there[p] for k, p in MARKS.items() if k in CAPS},
            "hotel_frontages": 1, "shared_stadium_footprints": 1, "snow_exterior_ready": False,
            "story_gate_activated": False, "complete_outdoor_map": False,
            "verified_r08_and_outer_geometry_unchanged": True,
            "new_ids": 0, "events": 0, "transfers": 0, "native": False, "installed": False,
            "map_sha256": sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), read("galar_route05_source_roles.json")
        self.r08, self.coast, self.r07 = route08.layout(), outer.layout(), route07.layout()

    def compile(self):
        return compile_plaza(self.rows, self.proof, self.r08, self.coast, self.r07)

    def test_deterministic_architectural_scope_only(self):
        r = self.compile()
        self.assertEqual(r, self.compile())
        self.assertEqual((r["shared_stadium_footprints"], r["hotel_frontages"], r["sealed"]), (1, 1, 4))
        self.assertFalse(r["snow_exterior_ready"] or r["complete_outdoor_map"] or r["storm_or_story_gate_activated"])

    def test_each_route_or_facade_cannot_be_opened(self):
        for p in CAPS.values():
            with self.subTest(cap=p), self.assertRaisesRegex(ValueError, "stay capped"):
                self.rows = layout()
                outer.change(self.rows, p, "P")
                self.compile()

    def test_thermal_water_is_not_walkable_or_replaceable(self):
        outer.change(self.rows, (30, 22), "P")
        with self.assertRaisesRegex(ValueError, "thermal pool"):
            self.compile()
        self.rows = layout()
        self.proof = deepcopy(self.proof)
        self.proof["roles"]["1072"][0] = 0
        with self.assertRaisesRegex(ValueError, "native role"):
            self.compile()

    def test_both_thermal_pool_flanks_required(self):
        for p in CUT_WEST:
            outer.change(self.rows, p, "B")
        with self.assertRaisesRegex(ValueError, "dry plaza"):
            self.compile()

    def test_neither_prior_geometry_may_drift(self):
        for name in ("r08", "coast"):
            orig = getattr(self, name).copy()
            p = route08.MARKS["route07"] if name == "r08" else outer.MARKS["bay"]
            outer.change(getattr(self, name), p, ",")
            with self.subTest(map=name), self.assertRaisesRegex(ValueError, "exact prior"):
                self.compile()
            setattr(self, name, orig)

    def test_no_live_city_or_route09_identity(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:circhester"]["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "reference-only Circhester"):
            reservations(reg, cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_plaza(layout(), read("galar_route05_source_roles.json"),
                                  route08.layout(), outer.layout(), route07.layout()), sort_keys=True))
    unittest.main(verbosity=2)
