"""B08c Wyndon east stadium forecourt, original dry Kanto map study.

In-game captures show the bridge and stairs:
https://cdn.mos.cms.futurecdn.net/VgPXZBnU7tYoAMY8tSm9wQ.png
https://archives.bulbagarden.net/wiki/File:Wyndon_Stadium_SwSh.png
The capture-backed guide puts the bridge south of the stadium, stalls around
its base, and North Pokémon Center west of those stairs:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon/
No copied images/geometry, Cup activation, transport or indoor stadium.
"""
from copy import deepcopy
import json
import unittest

import galar_b06c_outer_spikemuth_sealed as coast
import galar_b07a_spikemuth_dry_alley as render
import galar_b08a_wyndon_station_upper as station
import galar_b08b_wyndon_south_plaza as square
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_postwick_pilot import check
from galar_route05 import read

MID, SIZE = 7036, (69, 49)
SQUARE_SHA = "2b7636f062d2835708441b33d6b187ed8daf39f526fcc908702ed9e666585831"
CAP = {"city_boulevard": (34, 48), "stadium": (36, 4), "north_center": (17, 11)}
MARK = {"city_boulevard": (34, 47), "stadium": (36, 5), "north_center": (17, 12),
        "south_bridge": (34, 35), "north_bridge": (34, 28), "stairs_base": (36, 14),
        "stairs_landing": (36, 7), "stall_west": (25, 20), "stall_east": (49, 20)}
ROLES = {**coast.ROLES, "D": (688, 0, 0)}
DECK = rectangle(31, 29, 37, 34)
WATER = rectangle(1, 29, 67, 34) - DECK
STAIR = rectangle(33, 8, 39, 12)
STAIR_CUT = rectangle(33, 10, 39, 10)
STALLS = rectangle(22, 17, 27, 19) | rectangle(47, 17, 52, 19)
BUILD = rectangle(29, 1, 44, 4) | rectangle(12, 7, 22, 11) | STALLS
DRY = rectangle(29, 35, 40, 44) | rectangle(31, 42, 37, 47) | rectangle(13, 13, 56, 28) | \
    rectangle(15, 12, 19, 14) | rectangle(29, 5, 43, 7) | STAIR | DECK


def layout():
    w, h = SIZE
    return ["".join("X" if (x,y) in BUILD else "W" if (x,y) in WATER else
                    "D" if (x,y) in DECK else "P" if (x,y) in STAIR or (x,y) in DRY and x in (34, 35, 36)
                    else "." if (x,y) in DRY else "B" for x in range(w)) for y in range(h)]


def reservations(reg, cat):
    station.reservations(reg, cat)
    key = "galar:swsh:wyndon_stadium"
    check([k for k,v in reg["maps"].items() if v.get("id") == MID] == [key] and
          reg["maps"][key]["owner"] == "galar" and reg["maps"][key]["state"] == "reserved" and
          [v for v in cat["maps"] if v["id"] == MID or v["key"] == key] ==
          [{"id": MID, "key": key, "name": "Wyndon Stadium", "source_code": "named_area", "state": "reference_only"}],
          "the stadium must remain reference-only, not a playable map")


def compile_forecourt(rows, proof, lower):
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "requires exact verified Kanto Outside palette")
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "verified Kanto role changed")
    xy, dry, digest = render.render(rows, SIZE, ROLES, 1)
    w, h = SIZE
    check(all(r == "B" for (x,y),r in xy.items() if x in (0,w-1) or y in (0,h-1)) and
          xy[CAP["stadium"]] == xy[CAP["north_center"]] == "X",
          "all three approach thresholds stay closed")
    check({p for p,r in xy.items() if r == "D"} == DECK and {p for p,r in xy.items() if r == "W"} == WATER,
          "the only bridge must not gain another river shortcut")
    check({p for p,r in xy.items() if r == "X"} == BUILD and all(xy[p] == "P" for p in STAIR),
          "stairs, closed facades and nonservice stalls must remain exact")
    start, end, center = (MARK[k] for k in ("city_boulevard", "stadium", "north_center"))
    there, back = walk(start, dry), walk(end, dry)
    check(dry == set(there) == set(back) and set(MARK.values()) <= dry and
          all(p not in dry and sum(abs(a-b) for a,b in zip(p,MARK[k])) == 1 for k,p in CAP.items()),
          "three sealed frontages must all be approachable")
    check(CAP["north_center"][0] < CAP["stadium"][0] and end[1] < min(y for _,y in DECK) < start[1],
          "stadium across and north of bridge, other Center west of its stairs")
    for y in range(29, 35):
        cut = {p for p in DECK if p[1] == y}
        reached = walk(start, dry-cut)
        check(len(cut) == 7 and {p for p in dry if p[1] == y} == cut and end not in reached and center not in reached,
              "the authored deck must be the sole crossing")
    no_stairs = walk(start, dry-STAIR_CUT)
    check(STAIR_CUT <= dry and end not in no_stairs and center in no_stairs and there[end] == back[start],
          "stairs are required to reach stadium, not the side Center")
    check(lower["map_sha256"] == SQUARE_SHA and lower["station_fragments_preserved"] and
          lower["closed_approaches"] == 3 and lower["events"] == lower["transfers"] == 0,
          "preserve exact lower plaza and both sealed station fragments")
    return {"marker": "MAPID_GALAR_B08C_WYNDON_STADIUM_FORECOURT_SOURCE_OK", "stadium_reference_only": MID,
            "size": SIZE, "dry": len(dry), "dry_landmarks": len(MARK), "closed_approaches": len(CAP),
            "bridge_deck": len(DECK), "bridge_width": 7, "stair_width": len(STAIR_CUT),
            "stationary_river": len(WATER), "inert_stall_cells": len(STALLS),
            "steps_from_boulevard_each_way": {"stadium": there[end], "north_center": there[center]},
            "lower_and_station_preserved": True, "city_link_proven": False, "stadium_interior": False,
            "champion_cup": False, "events": 0, "transfers": 0, "new_ids": 0, "native": False, "installed": False,
            "map_sha256": digest}


def prior(proof):
    return square.compile_square(square.layout(), proof, square.prior_station())


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = read("galar_route05_source_roles.json")
        cls.lower = prior(cls.proof)

    def compile(self, rows):
        return compile_forecourt(rows, self.proof, self.lower)

    def test_exterior_only_and_deterministic(self):
        r = self.compile(layout())
        self.assertEqual(r, self.compile(layout()))
        self.assertEqual((r["closed_approaches"], r["bridge_width"], r["transfers"]), (3, 7, 0))
        self.assertFalse(r["champion_cup"] or r["city_link_proven"] or r["stadium_interior"])

    def test_can_open_neither_facades_nor_city(self):
        for p in CAP.values():
            r = layout()
            coast.change(r, p, "P")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "thresholds stay closed"):
                self.compile(r)

    def test_do_not_allow_river_bypass_or_bridge_removal(self):
        for p,t in (((28, 31), "D"), ((34, 31), "W")):
            r = layout()
            coast.change(r, p, t)
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "river shortcut"):
                self.compile(r)

    def test_stair_patch_must_not_become_blocked_or_shifted(self):
        r = layout()
        coast.change(r, (35, 10), "B")
        with self.assertRaisesRegex(ValueError, "stairs, closed facades"):
            self.compile(r)

    def test_south_plaza_and_station_receipt_pinned(self):
        evidence = deepcopy(self.lower)
        evidence["station_fragments_preserved"] = False
        with self.assertRaisesRegex(ValueError, "preserve exact lower"):
            compile_forecourt(layout(), self.proof, evidence)

    def test_no_stadium_id_activation(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:wyndon_stadium"]["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "remain reference-only"):
            reservations(reg, cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    roles = read("galar_route05_source_roles.json")
    print(json.dumps(compile_forecourt(layout(), roles, prior(roles)), sort_keys=True))
    unittest.main(verbosity=2)
