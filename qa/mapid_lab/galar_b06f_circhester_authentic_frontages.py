"""B06f original revision of the Circhester dry block, source QA only.

TPCi's Galar Tour Brochure, pp. 16–17, places both roads south of city
and separates the bath from the main-square fountain in reference images:
https://assets.pokemon.com/assets/cms2/pdf/video-game/sword-shield/Galar_Tour_Brochure_US.pdf#page=17
The independent first-hand gameplay recording and guide screenshots document
two Ionia buildings north of the fountain and the street south of the bath:
https://www.youtube.com/watch?v=T5oac4sx7e4
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-gym-challenge-part-2/circhester/
All grid coordinates, strokes and passability below are a Kanto-tile adaptation,
not source map coordinates, a city seam, an install, or a complete snowy city.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b06c_outer_spikemuth_sealed as outer
import galar_b06d_circhester_architecture as old
import galar_b06e_hotel_ionia_dry_shells as hotel
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7008, (74, 53)
CAPS = {"route08_steamdrift": (16, 52), "route09": (60, 52),
        "hotel_west": (20, 22), "hotel_east": (53, 22), "stadium": (37, 3)}
MARKS = {"route08_steamdrift": (16, 51), "route09": (60, 51),
         "hotel_west": (20, 23), "hotel_east": (53, 23), "stadium": (37, 4),
         "square": (37, 38), "fountain_west": (32, 33), "fountain_east": (42, 33),
         "bath_south": (37, 18), "bath_west": (30, 14), "bath_east": (45, 14), "bath_north": (37, 9)}
FOUNTAIN = rectangle(35, 30, 39, 37) | rectangle(33, 32, 41, 35)
BATH = rectangle(31, 10, 44, 17)
WEST = rectangle(14, 19, 26, 21) | rectangle(16, 22, 24, 22)
EAST = {(SIZE[0]-1-x, y) for x, y in WEST}
STADIUM = rectangle(29, 1, 45, 3)
ROAD_CUTS = {"route08_steamdrift": rectangle(14, 47, 18, 47), "route09": rectangle(58, 47, 62, 47)}
HOTEL_HASHES = {
    "west_lobby": "4f970ea72e0bb29becd1ba78c15f60b6a3e83094c6ec2d6ce4300a4eb043beef",
    "east_lobby": "563fac835fe3e7f7cb24968d4444d8d493f98abc96a85b6c26098186ab5c70a6",
    "west_hall": "0e88304dec9b7de915182bb247f4bb26181170309ff24b4e8f4fdb01f1fd7254",
    "east_hall": "84654f0ea5d0ef0ec4094785e562468a2f7d16b004c78ff369a7a1e269c57961",
}


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]
    floor = (rectangle(14, 43, 18, 51) | rectangle(58, 43, 62, 51) |
             rectangle(12, 24, 65, 45) | rectangle(17, 23, 23, 26) | rectangle(50, 23, 56, 26) |
             rectangle(34, 18, 40, 28) | rectangle(26, 8, 49, 19) |
             rectangle(34, 4, 40, 9))
    for x, y in floor:
        rows[y][x] = "." if (x+y) % 2 else ","
    walks = rectangle(16, 42, 17, 51) | rectangle(59, 42, 60, 51) | \
        rectangle(16, 40, 60, 43) | rectangle(20, 23, 21, 29) | \
        rectangle(52, 23, 53, 29) | rectangle(36, 18, 38, 28) | rectangle(36, 4, 38, 9)
    check(walks <= floor, "paving leaves the dry walkway")
    for x, y in walks:
        rows[y][x] = "P"
    for x, y in WEST | EAST | STADIUM:
        rows[y][x] = "X"
    for x, y in FOUNTAIN | BATH:
        rows[y][x] = "W"
    return ["".join(row) for row in rows]


def compile_block(rows, outside, hotel_receipt):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= old.ROLES.keys() for row in rows),
          "invalid city dry study grid")
    xy = {(x, y): tile for y, row in enumerate(rows) for x, tile in enumerate(row)}
    check(all(tile == "B" for (x, y), tile in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[CAPS[k]] == "X" for k in ("hotel_west", "hotel_east", "stadium")),
          "five approaches must remain capped")
    check({p for p, tile in xy.items() if tile == "X"} == WEST | EAST | STADIUM,
          "two hotel frontages and one shared stadium must stay distinct")
    check({p for p, tile in xy.items() if tile == "W"} == FOUNTAIN | BATH and
          len(walk(next(iter(FOUNTAIN)), FOUNTAIN | BATH)) == len(FOUNTAIN) and
          max(y for _, y in BATH) < min(y for _, y in FOUNTAIN),
          "northern bath and square fountain must remain separate and inert")
    check((outside["palette_slot"], outside["archive_sha256"], outside["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "exact Kanto Outside archive and palette required")
    flags = [0] * (max(t[0] for t in old.ROLES.values()) + 1)
    for tile, mask, tag in old.ROLES.values():
        check(outside["roles"].get(str(tile)) == [mask, 0, tag], "verified Kanto Outside tile role changed")
        flags[tile] = mask
    tiles = [old.ROLES[tile][0] for tile in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    from_square = walk(MARKS["square"], dry)
    check(dry == set(from_square) == {p for p, tile in xy.items() if not old.ROLES[tile][1]} and
          set(MARKS.values()) <= dry, "the authentic dry approaches must reach the square")
    check(CAPS["route08_steamdrift"][0] < CAPS["route09"][0] and all(
        CAPS[k] == (MARKS[k][0], h-1) and MARKS[k][1] == h-2 for k in ROAD_CUTS),
        "both roads approach from the southern edge, without a world seam")
    check(CAPS["hotel_west"][0] < min(x for x, _ in FOUNTAIN) and
          CAPS["hotel_east"][0] > max(x for x, _ in FOUNTAIN) and
          all(CAPS[k][1] < min(y for _, y in FOUNTAIN) for k in ("hotel_west", "hotel_east")),
          "Ionia's two wings must be separately north-west and north-east of the fountain")
    steps = {}
    for k, p in CAPS.items():
        stand = MARKS[k]
        check(p not in dry and sum(abs(a-b) for a, b in zip(p, stand)) == 1 and
              from_square[stand] == walk(stand, dry)[MARKS["square"]],
              "each closed entry must have a dry reversible approach")
        steps[k] = from_square[stand]
    for k, cut in ROAD_CUTS.items():
        other = next(x for x in ROAD_CUTS if x != k)
        dry_side = walk(MARKS["square"], dry - cut)
        check(cut <= dry and MARKS[k] not in dry_side and MARKS[other] in dry_side and
              MARKS["hotel_west"] in dry_side and MARKS["hotel_east"] in dry_side,
              "each distinct southern road has its own choke point; no alternate exit or bypass")
    check({k: v["hash"] for k, v in hotel_receipt["floors"].items()} == HOTEL_HASHES and
          not hotel_receipt["exterior_linked"] and not hotel_receipt["lift_transfers_enabled"] and
          hotel_receipt["transfers"] == hotel_receipt["events"] == hotel_receipt["id_assignments"] == 0,
          "all four prior Hotel Ionia floors must remain exact and unlinked")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"], a["@tileset_id"]) == (w, h, 1) and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "exact exterior three-layer round trip failed")
    return {"marker": "MAPID_GALAR_B06F_CIRCHESTER_REVISED_SOUTH_AND_TWIN_IONIA_OK",
            "size": SIZE, "reference_map_id": MID, "dry": len(dry), "landmarks": len(MARKS),
            "sealed": len(CAPS), "two_south_road_stances": True, "hotel_frontages": 2,
            "fountain_cells": len(FOUNTAIN), "bath_cells": len(BATH), "both_basins_inert": True,
            "steps_from_square_each_way": steps, "four_hotel_floors_unchanged": True, "snow_ready": False,
            "native": False, "installed": False, "world_alignment_verified": False, "complete_outdoor_map": False,
            "new_ids": 0, "events": 0, "transfers": 0, "map_sha256": sha256(raw).hexdigest()}


def verified_hotel(outside):
    return hotel.compile_hotel(hotel.layout(), hotel.interior.role_observation(), old.layout(), outside)


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outside = read("galar_route05_source_roles.json")
        cls.hotel_result = verified_hotel(cls.outside)

    def test_deterministic_revised_footprint_stays_non_native(self):
        a = compile_block(layout(), self.outside, self.hotel_result)
        self.assertEqual(a, compile_block(layout(), self.outside, self.hotel_result))
        self.assertEqual((a["hotel_frontages"], a["sealed"], a["transfers"]), (2, 5, 0))
        self.assertFalse(a["snow_ready"] or a["world_alignment_verified"] or a["complete_outdoor_map"])

    def test_reject_opening_five_caps(self):
        for p in CAPS.values():
            rows = layout()
            outer.change(rows, p, "P")
            with self.subTest(at=p), self.assertRaisesRegex(ValueError, "remain capped"):
                compile_block(rows, self.outside, self.hotel_result)

    def test_reject_two_basins_collapsing_to_one_or_becoming_walkable(self):
        for p, tile in (((37, 13), "P"), ((37, 27), "W")):
            rows = layout()
            outer.change(rows, p, tile)
            with self.subTest(at=p), self.assertRaisesRegex(ValueError, "separate and inert"):
                compile_block(rows, self.outside, self.hotel_result)

    def test_reject_a_south_road_bypass(self):
        rows = layout()
        for y in range(45, 50):
            outer.change(rows, (13, y), ".")
        with self.assertRaisesRegex(ValueError, "own choke point"):
            compile_block(rows, self.outside, self.hotel_result)

    def test_reject_a_collapsed_ionia_wing(self):
        rows = layout()
        outer.change(rows, (53, 19), "B")
        with self.assertRaisesRegex(ValueError, "frontages"):
            compile_block(rows, self.outside, self.hotel_result)

    def test_reject_interior_drift_or_activation(self):
        r = deepcopy(self.hotel_result)
        r["floors"]["east_hall"]["hash"] = r["floors"]["west_hall"]["hash"]
        with self.assertRaisesRegex(ValueError, "remain exact and unlinked"):
            compile_block(layout(), self.outside, r)


if __name__ == "__main__":
    hotel.identity_free(read("extended_registry.json"), read("galar_lab_candidate.json"))
    proof = read("galar_route05_source_roles.json")
    print(json.dumps(compile_block(layout(), proof, verified_hotel(proof)), sort_keys=True))
    unittest.main(verbosity=2)
