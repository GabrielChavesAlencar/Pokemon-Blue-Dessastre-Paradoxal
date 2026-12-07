"""Galar B04b: authored Hulbury exterior; no live doors, water travel or actors."""
from hashlib import sha256
import json
import struct
import unittest
from copy import deepcopy

from galar_postwick_pilot import check, dry_cells, loads, map_bytes, reachable
from galar_route05 import read, validate_ids as validate_route05

MID, KEY, SIZE = 7004, "galar:swsh:hulbury", (64, 40)
MINE_KEY = "galar:swsh:galar_mine_2"
# Semantic landmarks from GD02/GD05; coordinates are this adaptation, not donor data.
MARKS = {
    "route_05": (1, 18), "station": (14, 9), "restaurant": (24, 15),
    "market": (32, 18), "stadium": (48, 12), "lighthouse": (55, 21),
    "mine_2": (62, 22), "pier_west": (17, 33), "pier_east": (43, 35),
}
CAPS = {
    "route_05": (0, 18), "station": (14, 8), "restaurant": (24, 14),
    "stadium": (48, 11), "lighthouse": (55, 20), "mine_2": (63, 22),
}
ROLE_TILES = {".":385, "P":484, "D":688, "B":808, "X":1668, "W":1072}
BLOCKED = {"B", "X", "W"}


def rectangle(x1, y1, x2, y2):
    return {(x, y) for x in range(x1, x2 + 1) for y in range(y1, y2 + 1)}


def layout():
    width, height = SIZE
    rows = [["B"] * width for _ in range(height)]

    def paint(points, symbol):
        for x, y in points:
            check(0 < x < width - 1 and 0 < y < height - 1, "paint on sealed edge")
            rows[y][x] = symbol

    # Split uphill piazza and lower wharf by a wall, linked by two dry stairs.
    paint(rectangle(1, 12, 62, 23) | rectangle(9, 9, 34, 11) |
          rectangle(43, 12, 52, 14) | rectangle(7, 25, 58, 27), ".")
    paint(rectangle(1, 18, 62, 19) | rectangle(13, 9, 15, 18) |
          rectangle(23, 15, 25, 18) | rectangle(46, 12, 49, 18) |
          rectangle(54, 21, 57, 22) | rectangle(31, 17, 34, 19), "P")
    paint(rectangle(1, 24, 62, 24), "X")
    paint(rectangle(14, 23, 17, 27) | rectangle(42, 23, 45, 27), "P")
    paint(rectangle(1, 28, 62, 38), "W")
    paint(rectangle(16, 27, 18, 34) | rectangle(14, 32, 20, 34) |
          rectangle(42, 27, 44, 36) | rectangle(40, 34, 46, 36), "D")
    paint(rectangle(9, 6, 19, 8) | rectangle(22, 11, 26, 14) |
          rectangle(44, 8, 52, 11) | rectangle(53, 16, 57, 20), "X")
    return ["".join(row) for row in rows]


def reservations(registry, candidate):
    validate_route05(registry, candidate)
    entries = registry["maps"]
    matches = [m for m in candidate["maps"] if m["key"] == MINE_KEY or m["id"] == 7027]
    check([k for k, m in entries.items() if m.get("id") == 7027] == [MINE_KEY] and
          entries[MINE_KEY]["owner"] == "galar" and entries[MINE_KEY]["state"] == "reserved" and
          matches == [{"id":7027, "key":MINE_KEY, "name":"Galar Mine No. 2",
                       "source_code":"named_area", "state":"reference_only"}],
          "Hulbury must keep Mine 2 distinct and reserved")


def compile_geometry(rows, proof):
    width, height = SIZE
    check(len(rows) == height and all(len(r) == width and set(r) <= ROLE_TILES.keys() for r in rows),
          "bad exterior grid")
    cells = {(x, y): c for y, r in enumerate(rows) for x, c in enumerate(r)}
    edge = {(x, y) for x, y in cells if x in (0, width - 1) or y in (0, height - 1)}
    check(all(cells[p] == "B" for p in edge), "outer edge must stay sealed")
    check(all(cells[p] in BLOCKED for p in CAPS.values()), "closed landmark must stay sealed")
    check(all(cells[p] == "D" for k, p in MARKS.items() if k.startswith("pier_")), "pier deck missing")

    # Reuses only actual static Kanto Outside role observations from Route 5.
    stored = proof["roles"]
    check(proof["palette_slot"] == 1 and proof["receipt"]["atlas_sha256"] ==
          "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650",
          "wrong Kanto Outside receipt")
    flags = [0] * (max(ROLE_TILES.values()) + 1)
    for symbol, tile in ROLE_TILES.items():
        expected = [15 if symbol in BLOCKED else 0, 0, 6 if symbol == "W" else 0]
        check(stored.get(str(tile)) == expected, "Kanto Outside passage, priority or terrain changed")
        flags[tile] = expected[0]
    tiles = [ROLE_TILES[c] for c in cells.values()] + [0] * (2 * width * height)
    dry = dry_cells(width, height, tiles, flags)
    check(dry == {p for p, c in cells.items() if c not in BLOCKED}, "symbolic and native flag topology differ")
    check(reachable(MARKS["route_05"], dry) == dry and set(MARKS.values()) <= dry,
          "disconnected dry landmark or corridor")
    plaza_and_wharf = reachable(MARKS["route_05"], dry - {(x, 24) for x in range(width)})
    check(MARKS["pier_west"] not in plaza_and_wharf and MARKS["pier_east"] not in plaza_and_wharf,
          "unreviewed bypass around stairs")
    for first, last in ((14, 17), (42, 45)):
        without_one = reachable(MARKS["route_05"], dry - {(x, 24) for x in range(first, last + 1)})
        check({MARKS["pier_west"], MARKS["pier_east"]} <= without_one, "each stair must keep port access")
    raw = map_bytes(width, height, tiles, proof["palette_slot"])
    again = loads(raw)
    attrs = again.attrs
    check(again.name == "RPG::Map" and (attrs["@width"], attrs["@height"]) == SIZE and attrs["@tileset_id"] == 1
          and attrs["@events"] == {} and attrs["@encounter_list"] == [] and
          attrs["@autoplay_bgm"] is False and attrs["@autoplay_bgs"] is False and
          attrs["@data"].data == struct.pack("<5I", 3, width, height, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles),
          "map did not round-trip the exact three layers with inert globals")
    return {
        "marker":"MAPID_GALAR_B04B_HULBURY_SEALED_SOURCE_OK", "reference_map_id":MID,
        "size":list(SIZE), "dry":len(dry), "water":sum(c == "W" for c in cells.values()),
        "deck":sum(c == "D" for c in cells.values()), "stairs":2, "sealed":len(CAPS),
        "connected_landmarks":len(MARKS), "events":0, "transfers":0, "new_ids":0,
        "integrated":False, "native":False, "map_sha256":sha256(raw).hexdigest(),
    }


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = layout()
        cls.proof = read("galar_route05_source_roles.json")

    def alter(self, point, c):
        x, y = point
        changed = self.rows[:]
        changed[y] = changed[y][:x] + c + changed[y][x + 1:]
        return changed

    def test_sealed_geo_and_deterministic_round_trip(self):
        good = compile_geometry(self.rows, self.proof)
        self.assertEqual(good, compile_geometry(layout(), self.proof))
        self.assertEqual((good["sealed"], good["events"], good["transfers"], good["new_ids"]), (6, 0, 0, 0))
        self.assertGreater(good["water"], 500)

    def test_every_door_cap_must_stay_sealed(self):
        for name, point in CAPS.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                compile_geometry(self.alter(point, "P"), self.proof)

    def test_each_stair_is_independent(self):
        broken = self.rows[:]
        broken[24] = broken[24][:14] + "XXXX" + broken[24][18:]
        with self.assertRaisesRegex(ValueError, "each stair"):
            compile_geometry(broken, self.proof)

    def test_kanto_water_must_stay_blocked(self):
        bad = deepcopy(self.proof)
        bad["roles"]["1072"][0] = 0
        with self.assertRaisesRegex(ValueError, "Kanto Outside passage"):
            compile_geometry(self.rows, bad)

    def test_mine2_cannot_alias(self):
        reg, plan = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, plan)
        reg["maps"]["galar:swsh:incorrect_alias"] = {"id":7027, "owner":"galar"}
        with self.assertRaisesRegex(ValueError, "distinct and reserved"):
            reservations(reg, plan)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_geometry(layout(), read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
