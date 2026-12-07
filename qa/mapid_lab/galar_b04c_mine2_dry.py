"""B04c: Galar Mine No. 2 dry mockup on previously verified Kanto cave roles.

Basin silhouettes occupy impassable rock until the actual cave water role is
authenticated. This study neither enables Surf nor edits map index or routes.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle, reservations as verify_hulbury
from galar_mine01 import ATLAS_SHA, TABLE_SHA, read, validate_ids as verify_mines
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, reachable, table_values

MID, KEY, SIZE = 7027, "galar:swsh:galar_mine_2", (58, 40)
OUTSKIRTS = "galar:swsh:motostoke_outskirts"
MARKS = {"hulbury":(1, 11), "outskirts":(56, 29), "north_basin":(20, 12),
         "south_basin":(39, 29), "track_west":(13, 10), "track_east":(46, 27),
         "ore_bend":(16, 25), "side_chamber":(12, 31)}
MOUTHS = ((0, 11), (57, 29))
TILES = {"B":494, ".":610, "P":609, "T":657, "O":557, "Q":521}
FLAGS = {"B":15, ".":0, "P":0, "T":0, "O":15, "Q":15}
BASINS = rectangle(20, 5, 33, 11) | rectangle(28, 30, 42, 35)


def reservations(reg, candidates):
    verify_hulbury(reg, candidates)
    verify_mines(reg, candidates)
    matches = [m for m in candidates["maps"] if m["key"] == OUTSKIRTS or m["id"] == 7028]
    check([k for k, m in reg["maps"].items() if m.get("id") == 7028] == [OUTSKIRTS] and
          reg["maps"][OUTSKIRTS]["owner"] == "galar" and reg["maps"][OUTSKIRTS]["state"] == "reserved" and
          matches == [{"id":7028,"key":OUTSKIRTS,"name":"Motostoke Outskirts",
                       "source_code":"named_area","state":"reference_only"}],
          "needs unique reserved Motostoke Outskirts identity")


def layout():
    w, h = SIZE
    m = [["B"] * w for _ in range(h)]

    def paint(points, symbol):
        for x, y in points:
            check(0 < x < w - 1 and 0 < y < h - 1, "attempted open edge")
            m[y][x] = symbol

    paint(rectangle(1, 7, 39, 15) | rectangle(34, 13, 39, 25) |
          rectangle(26, 20, 49, 28) | rectangle(43, 26, 56, 33) |
          rectangle(10, 21, 27, 33), ".")
    paint(rectangle(1, 11, 37, 12) | rectangle(35, 12, 37, 24) |
          rectangle(28, 23, 46, 24) | rectangle(44, 24, 46, 29) |
          rectangle(45, 28, 56, 29) | rectangle(16, 23, 28, 24) |
          rectangle(15, 24, 16, 31) | rectangle(12, 30, 16, 31) |
          rectangle(38, 28, 39, 29) | rectangle(38, 28, 44, 28), "P")
    paint(rectangle(8, 10, 17, 10) | rectangle(46, 27, 51, 27), "T")
    paint(rectangle(11, 22, 14, 22) | rectangle(17, 27, 19, 27) |
          rectangle(40, 22, 44, 22), "O")
    paint(BASINS, "Q")
    return ["".join(r) for r in m]


def compile_model(rows, baseline):
    w, h = SIZE
    check(len(rows) == h and all(len(r) == w and set(r) <= TILES.keys() for r in rows), "invalid model")
    terrain = {(x, y): c for y, r in enumerate(rows) for x, c in enumerate(r)}
    check(all(c == "B" for (x, y), c in terrain.items() if x in (0, w-1) or y in (0, h-1))
          and all(terrain[p] == "B" for p in MOUTHS), "mine mouths and edge must remain sealed")
    check({p for p, c in terrain.items() if c == "Q"} == BASINS, "unverified water footprints must stay sealed")
    check(baseline["source_palette_slot"] == 6 and baseline["receipt"]["atlas_sha256"] == ATLAS_SHA and
          baseline["tables"] == TABLE_SHA, "wrong Kanto Caves source receipt")
    roles = baseline["roles"]
    passage = [0] * (max(TILES.values()) + 1)
    for token, tile in TILES.items():
        check(roles[str(tile)] == [FLAGS[token], 0, 4 if token == "Q" else 0], "cave tile role changed")
        passage[tile] = FLAGS[token]
    tiles = [TILES[c] for c in terrain.values()] + [0] * (w * h * 2)
    dry = dry_cells(w, h, tiles, passage)
    check(dry == {p for p, c in terrain.items() if not FLAGS[c]}, "unexpected accessible cave tile")
    start, finish = MARKS["hulbury"], MARKS["outskirts"]
    check(set(MARKS.values()) <= dry and reachable(start, dry) == dry, "disconnected cave landmark")
    check(finish not in reachable(start, dry - {(x, 18) for x in range(w)}), "unexpected dry crossing")
    check(finish in reachable(start, dry - rectangle(10, 25, 25, 33)), "side chamber must remain optional")
    tracks = {p for p, c in terrain.items() if c == "T"}
    west = reachable(MARKS["track_west"], tracks)
    east = reachable(MARKS["track_east"], tracks)
    check(west.isdisjoint(east) and west | east == tracks and min(len(west), len(east)) >= 6,
          "distinct rail impressions required")
    raw = map_bytes(w, h, tiles, 6)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"]) == SIZE and a["@tileset_id"] == 6 and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"]
          and table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "dry draft did not round trip exactly")
    return {"marker":"MAPID_GALAR_B04C_SECOND_MINE_DRY_SOURCE_OK", "reference_map_id":MID,
            "size":list(SIZE), "dry":len(dry), "basin_placeholder_tiles":len(BASINS),
            "water_assets_proven":False, "rail_tiles":len(tracks), "sealed_mouths":len(MOUTHS),
            "new_ids":0, "events":0, "transfers":0, "integrated":False, "native":False,
            "map_sha256":sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), read("galar_mine01_source_roles.json")

    def change(self, x, y, token):
        data = self.rows[:]
        data[y] = data[y][:x] + token + data[y][x+1:]
        return data

    def test_model_round_trip_and_water_not_claimed(self):
        x = compile_model(self.rows, self.proof)
        self.assertEqual(x, compile_model(layout(), self.proof))
        self.assertFalse(x["water_assets_proven"])
        self.assertEqual(x["sealed_mouths"], 2)

    def test_reject_early_hulbury_and_outskirts_openings(self):
        for x, y in MOUTHS:
            with self.subTest(x=x), self.assertRaisesRegex(ValueError, "sealed"):
                compile_model(self.change(x, y, "P"), self.proof)

    def test_basin_does_not_open(self):
        with self.assertRaisesRegex(ValueError, "footprints"):
            compile_model(self.change(20, 11, "P"), self.proof)

    def test_cave_passage_is_pinned(self):
        bad = deepcopy(self.proof)
        bad["roles"]["521"][0] = 0
        with self.assertRaisesRegex(ValueError, "tile role"):
            compile_model(self.rows, bad)

    def test_outskirts_cannot_alias(self):
        reg, candidates = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, candidates)
        reg["maps"]["galar:swsh:outskirts_alias"] = {"owner":"galar","id":7028}
        with self.assertRaisesRegex(ValueError, "unique reserved"):
            reservations(reg, candidates)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_model(layout(), read("galar_mine01_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
