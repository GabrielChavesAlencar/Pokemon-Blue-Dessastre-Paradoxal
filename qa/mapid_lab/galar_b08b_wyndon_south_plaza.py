"""B08b dry Wyndon southern square: an original local geometry, not a seam.

TPCi labels the entrance monument in its Wyndon overview:
https://assets.pokemon.com/assets/cms2/pdf/video-game/sword-shield/Galar_Tour_Brochure_US.pdf#page=18
Game capture and accompanying first-hand documentation show the plaza's
central monument, Pokémon Center to the left, and rail frontage to its right:
https://www.gamerguides.com/assets/media/17/168/204_Wyndon.jpg
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon
https://www.youtube.com/watch?v=E0Wr5n5k_nA
No copied assets/coordinates, monument sprite, rail or city connections.
"""
from copy import deepcopy
import json
import unittest

import galar_b06c_outer_spikemuth_sealed as coast
import galar_b07a_spikemuth_dry_alley as model
import galar_b08a_wyndon_station_upper as station
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_b05e_ballonlea_stadium_shell import role_observation
from galar_postwick_pilot import check
from galar_route05 import read

MID, SIZE = 7010, (68, 45)
CAPS = {"route10": (34, 44), "south_center": (13, 9), "station": (38, 8)}
MARK = {"route10": (34, 43), "south_center": (13, 10), "station": (38, 9),
        "south_forecourt": (34, 37), "north_forecourt": (34, 16),
        "west_flank": (24, 27), "east_flank": (44, 27), "station_forecourt": (38, 14)}
CENTER = rectangle(7, 5, 19, 9)
STATION = rectangle(29, 3, 48, 8)
BASIN = rectangle(29, 20, 39, 32) | rectangle(26, 23, 42, 29)
PLINTH = rectangle(31, 24, 37, 28)
PLAZA = rectangle(23, 16, 45, 36) | rectangle(22, 21, 46, 31) | \
    rectangle(24, 12, 41, 17) | rectangle(9, 10, 23, 18) | rectangle(22, 12, 25, 17) | \
    rectangle(35, 9, 41, 12) | rectangle(31, 35, 37, 43)
CUT_W = rectangle(22, 27, 25, 27)
CUT_E = rectangle(43, 27, 46, 27)
STATION_HASHES = ("e0c0acfc0c19e53b3352dca756a6db596d0751a9dada2cf9d1ac5a9dc2930729",
                  "3ace0a2e7c0cd8fdf4e6d7f0aaf29a113c10b520fedb8fbf44fa50d7bf478b4a")


def layout():
    w, h = SIZE
    return ["".join("X" if (x, y) in CENTER | STATION | PLINTH else "W" if (x, y) in BASIN else
                    "P" if (x, y) in PLAZA and (x % 3 == 1 or y in (16, 36)) else
                    "." if (x, y) in PLAZA else "B" for x in range(w)) for y in range(h)]


def compile_square(rows, proof, prior):
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "wrong Kanto Outside source")
    for tile, mask, tag in coast.ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "wrong native Kanto role")
    xy, dry, digest = model.render(rows, SIZE, coast.ROLES, 1)
    w, h = SIZE
    check(all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          xy[CAPS["south_center"]] == xy[CAPS["station"]] == "X", "all three public stances must stay capped")
    check({p for p, v in xy.items() if v == "X"} == STATION | CENTER | PLINTH and
          {p for p, v in xy.items() if v == "W"} == BASIN - PLINTH,
          "verified monument basin and building outlines must stay inert")
    check(CAPS["south_center"][0] < CAPS["station"][0] and CAPS["route10"][1] == h-1 and
          MARK["station"][1] < min(y for _, y in BASIN),
          "south arrival and station/right-of-center order must stay intact")
    start, goal = MARK["route10"], MARK["station"]
    there, back = walk(start, dry), walk(goal, dry)
    check(set(there) == dry == set(back) and set(MARK.values()) <= dry and
          all(p not in dry and sum(abs(a-b) for a,b in zip(p, MARK[k])) == 1 for k,p in CAPS.items()),
          "three sealed frontages must nevertheless be approachable on foot")
    check(CUT_W | CUT_E <= dry and goal not in walk(start, dry-CUT_W-CUT_E),
          "no third dry shortcut through the central monument")
    flanks = {}
    for k, cut in (("west", CUT_E), ("east", CUT_W)):
        one = dry - cut
        a, b = walk(start, one), walk(goal, one)
        check(goal in a and start in b and a[goal] == b[start], "each flanking path must be reversible")
        flanks[k] = a[goal]
    check((prior["lower"]["hash"], prior["upper"]["hash"]) == STATION_HASHES and prior["sealed_entries"] == 4 and
          prior["station_id"] is None and prior["transfers"] == prior["events"] == 0 and not prior["floor_linked"],
          "both exact previous station fragments must remain separate and sealed")
    return {"marker": "MAPID_GALAR_B08B_WYNDON_SOUTH_PLAZA_SOURCE_OK", "city_reference_only": MID, "size": SIZE,
            "dry": len(dry), "dry_landmarks": len(MARK), "closed_approaches": len(CAPS),
            "monument_footprint": len(PLINTH), "inert_basin": len(BASIN-PLINTH), "station_steps_by_flank": flanks,
            "center_steps": there[MARK["south_center"]], "station_fragments_preserved": True,
            "complete_city": False, "route_transfer_verified": False, "monument_sprite": False, "monorail": False,
            "events": 0, "transfers": 0, "new_ids": 0, "native": False, "installed": False, "map_sha256": digest}


def prior_station():
    return station.compile_shell(*station.layouts(), role_observation(), *station.prior())


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = read("galar_route05_source_roles.json")
        cls.prior = prior_station()

    def compile(self, r):
        return compile_square(r, self.proof, self.prior)

    def test_deterministic_distinct_south_precinct(self):
        x = self.compile(layout())
        self.assertEqual(x, self.compile(layout()))
        self.assertEqual((x["closed_approaches"], x["events"], x["transfers"]), (3, 0, 0))
        self.assertFalse(x["monorail"] or x["complete_city"] or x["route_transfer_verified"])

    def test_route_center_and_station_must_not_open(self):
        for p in CAPS.values():
            r = layout()
            coast.change(r, p, ".")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "must stay capped"):
                self.compile(r)

    def test_basin_or_monument_cannot_become_walkable(self):
        for p in ((27, 26), (34, 26)):
            r = layout()
            coast.change(r, p, "P")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "remain|stay inert"):
                self.compile(r)

    def test_reject_third_monument_flank(self):
        r = layout()
        for y in range(22, 33):
            coast.change(r, (21, y), ".")
        coast.change(r, (22, 22), ".")
        coast.change(r, (22, 32), ".")
        with self.assertRaisesRegex(ValueError, "third dry shortcut"):
            self.compile(r)

    def test_first_and_second_station_fragments_both_pinned(self):
        for key in ("lower", "upper"):
            prior = deepcopy(self.prior)
            prior[key]["hash"] = "0" * 64
            with self.subTest(floor=key), self.assertRaisesRegex(ValueError, "both exact previous"):
                compile_square(layout(), self.proof, prior)

    def test_wyndon_registration_is_not_activated(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        station.reservations(reg, cat)
        reg["maps"]["galar:swsh:wyndon"]["state"] = "live"
        with self.assertRaisesRegex(ValueError, "remain reference-only"):
            station.reservations(reg, cat)


if __name__ == "__main__":
    station.reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_square(layout(), read("galar_route05_source_roles.json"), prior_station()), sort_keys=True))
    unittest.main(verbosity=2)
