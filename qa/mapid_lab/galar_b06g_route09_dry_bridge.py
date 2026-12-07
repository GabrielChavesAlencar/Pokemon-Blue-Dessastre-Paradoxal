"""B06g dry north Route 9 study: one bridge between two banks, no crossings.

The official Galar brochure places Route 9 south of Circhester. The in-game
route recordings and captured guide document its north entry, bridge before
the grass, and separate Circhester Bay below:
https://assets.pokemon.com/assets/cms2/pdf/video-game/sword-shield/Galar_Tour_Brochure_US.pdf#page=17
https://www.youtube.com/watch?v=O6hQXqAjRgA
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-gym-challenge-part-2/route-9/
Original Kanto roles and authored grid only; no snow, fishing, NPC, bay sector,
bike, water crossing, or live link. Coords are not donor/template bytes.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b06c_outer_spikemuth_sealed as coast
import galar_b06e_hotel_ionia_dry_shells as hotel
import galar_b06f_circhester_authentic_frontages as city
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7019, (61, 43)
CITY_SHA = "32432fdfd4d8e29eae5850d52114878c3f40c7f2595542c008e7253ffdec1883"
CAP = {"circhester": (35, 0), "bay": (45, 42)}
STAND = {"circhester": (35, 1), "bay": (45, 41), "north_bank": (18, 14),
         "north_bridge": (27, 14), "south_bridge": (27, 22), "grass_approach": (41, 28),
         "south_bank": (49, 22), "bayward_lane": (45, 37)}
DECK = rectangle(26, 15, 28, 21)
RIVER = rectangle(1, 15, 59, 21) - DECK
BRIDGE_CUT = rectangle(26, 18, 28, 18)
ROLES = {".": (385, 0, 0), ",": (386, 0, 0), "P": (484, 0, 0),
         "D": (688, 0, 0), "B": (808, 15, 0), "W": (1072, 15, 6)}


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]
    dry_banks = (rectangle(33, 1, 37, 10) | rectangle(15, 8, 49, 14) |
                 rectangle(17, 22, 51, 34) | rectangle(43, 32, 47, 41))
    for x, y in dry_banks:
        rows[y][x] = "." if (x+y) % 3 else ","
    for x, y in rectangle(34, 1, 35, 12) | rectangle(26, 11, 35, 12) | rectangle(26, 12, 28, 14) | \
            rectangle(26, 22, 28, 28) | rectangle(27, 27, 45, 28) | rectangle(44, 28, 46, 41):
        check((x, y) in dry_banks, "road paint may not add a bypass outside the banks")
        rows[y][x] = "P"
    for x, y in DECK:
        rows[y][x] = "D"
    for x, y in RIVER:
        rows[y][x] = "W"
    return ["".join(row) for row in rows]


def compile_approach(rows, proof, city_receipt):
    w, h = SIZE
    check(len(rows) == h and all(len(r) == w and set(r) <= ROLES.keys() for r in rows),
          "invalid dry Route 9 grid")
    xy = {(x, y): tile for y, row in enumerate(rows) for x, tile in enumerate(row)}
    check(all(tile == "B" for (x, y), tile in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[p] == "B" for p in CAP.values()), "both dry route caps must stay closed")
    check({p for p, v in xy.items() if v == "W"} == RIVER and
          {p for p, v in xy.items() if v == "D"} == DECK, "the single bridge must not gain a dry river shortcut")
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "requires exact known Kanto Outside role table")
    flags = [0] * (max(t[0] for t in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "native Kanto role changed")
        flags[tile] = mask
    tiles = [ROLES[tile][0] for tile in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    start, goal = STAND["circhester"], STAND["bay"]
    there, back = walk(start, dry), walk(goal, dry)
    check(dry == set(there) == set(back) == {p for p, v in xy.items() if not ROLES[v][1]} and
          set(STAND.values()) <= dry and there[goal] == back[start], "dry landmarks or backtrack disconnected")
    for y in range(15, 22):
        cut = {(x, y) for x in range(26, 29)}
        check({p for p in dry if p[1] == y} == cut and goal not in walk(start, dry-cut) and
              start not in walk(goal, dry-cut), "only the three-tile bridge may cross each river row")
    check(CAP["circhester"] == (start[0], start[1]-1) and CAP["bay"] == (goal[0], goal[1]+1),
          "local stand coordinates must face the closed north/south thresholds")
    check(city_receipt["map_sha256"] == CITY_SHA and city_receipt["sealed"] == 5 and
          city_receipt["two_south_road_stances"] and not city_receipt["world_alignment_verified"] and
          city_receipt["transfers"] == city_receipt["events"] == 0,
          "preserve exact corrected Circhester geometry without a world seam")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"], a["@tileset_id"]) == (w, h, 1) and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "exact no-event Route 9 binary study readback failed")
    return {"marker": "MAPID_GALAR_B06G_ROUTE09_BRIDGE_DRY_SOURCE_OK", "size": SIZE, "reference_map_id": MID,
            "connected_dry": len(dry), "dry_landmarks": len(STAND), "blocked_thresholds": len(CAP),
            "north_to_bayward_steps_each_way": there[goal], "deck_tiles": len(DECK), "deck_width": len(BRIDGE_CUT),
            "stationary_river_tiles": len(RIVER), "circhester_geometry_unchanged": True,
            "bay_sector_mapped": False, "water_mode_enabled": False, "snow_ready": False, "world_alignment_verified": False,
            "events": 0, "transfers": 0, "new_ids": 0, "installed": False, "native": False,
            "map_sha256": sha256(raw).hexdigest()}


def verified_city(proof):
    return city.compile_block(city.layout(), proof, city.verified_hotel(proof))


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = read("galar_route05_source_roles.json")
        cls.neighbor = verified_city(cls.proof)

    def test_original_dry_result_is_deterministic(self):
        a = compile_approach(layout(), self.proof, self.neighbor)
        self.assertEqual(a, compile_approach(layout(), self.proof, self.neighbor))
        self.assertEqual((a["blocked_thresholds"], a["deck_width"], a["transfers"]), (2, 3, 0))
        self.assertFalse(a["water_mode_enabled"] or a["bay_sector_mapped"] or a["world_alignment_verified"])

    def test_both_ends_remain_capped(self):
        for p in CAP.values():
            rows = layout()
            coast.change(rows, p, "P")
            with self.subTest(at=p), self.assertRaisesRegex(ValueError, "route caps"):
                compile_approach(rows, self.proof, self.neighbor)

    def test_refuse_fake_dry_bypass_and_broken_deck(self):
        for p, replacement in (((20, 18), "P"), ((27, 18), "W")):
            rows = layout()
            coast.change(rows, p, replacement)
            with self.subTest(at=p), self.assertRaisesRegex(ValueError, "single bridge"):
                compile_approach(rows, self.proof, self.neighbor)

    def test_refuse_confusing_water_or_deck_role(self):
        for tileid, mask in (("1072", 0), ("688", 15)):
            p = deepcopy(self.proof)
            p["roles"][tileid][0] = mask
            with self.subTest(tile=tileid), self.assertRaisesRegex(ValueError, "native Kanto role"):
                compile_approach(layout(), p, self.neighbor)

    def test_refuse_a_live_or_different_circhester(self):
        p = deepcopy(self.neighbor)
        p["transfers"] = 1
        with self.assertRaisesRegex(ValueError, "preserve exact"):
            compile_approach(layout(), self.proof, p)

    def test_no_route9_activation_in_the_registry(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        hotel.identity_free(reg, cat)
        reg["maps"]["galar:swsh:route_09"]["state"] = "live"
        with self.assertRaisesRegex(ValueError, "Circhester and Route 9"):
            hotel.identity_free(reg, cat)


if __name__ == "__main__":
    hotel.identity_free(read("extended_registry.json"), read("galar_lab_candidate.json"))
    roles = read("galar_route05_source_roles.json")
    print(json.dumps(compile_approach(layout(), roles, verified_city(roles)), sort_keys=True))
    unittest.main(verbosity=2)
