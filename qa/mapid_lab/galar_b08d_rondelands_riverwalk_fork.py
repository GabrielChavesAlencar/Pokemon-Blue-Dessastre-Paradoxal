"""B08d Rose of the Rondelands bridge/riverwalk fork study, not Rose Tower.

Game capture (also reproduced in the official Wyndon brochure) shows the canal,
bridge, clock tower and Ferris wheel:
https://assets.pokemon.com/assets/cms2/pdf/video-game/sword-shield/Galar_Tour_Brochure_US.pdf#page=19
https://www.youtube.com/watch?v=MyNoXbejP3c
Guide capture corroborates the hotel bridge going north from the commercial
street and a separate riverwalk continuing east on the near bank:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon/
The V-shaped occupied hotel footprint and sightseeing-only wheel are depicted
only as inert Kanto architectural silhouettes. No imported city art, interiors,
ride, train, teleport or connections. No street-wide reconstruction is claimed.
"""
from copy import deepcopy
import json
import unittest

import galar_b06c_outer_spikemuth_sealed as coast
import galar_b07a_spikemuth_dry_alley as model
import galar_b08a_wyndon_station_upper as station
import galar_b08c_wyndon_stadium_forecourt as stadium
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_postwick_pilot import check
from galar_route05 import read

SIZE, CITY_ID = (76, 48), 7010
CAP = {"commercial_avenue": (18, 47), "east_riverwalk": (75, 33), "hotel": (34, 10), "ferris_wheel": (59, 10)}
MARK = {"commercial_avenue": (18, 46), "east_riverwalk": (74, 33), "hotel": (34, 11), "ferris_wheel": (59, 11),
        "junction": (29, 33), "near_bridge": (29, 31), "far_bridge": (29, 23),
        "hotel_west_apron": (16, 16), "east_walk": (60, 33)}
ROLES = stadium.ROLES
DECK = rectangle(27, 24, 31, 30)
WATER = rectangle(1, 24, 74, 30) - DECK
HOTEL = rectangle(29, 6, 39, 10) | rectangle(23, 5, 30, 8) | rectangle(38, 5, 45, 8) | \
        rectangle(17, 3, 24, 6) | rectangle(44, 3, 51, 6)
WHEEL = rectangle(57, 4, 62, 10) | rectangle(55, 6, 64, 8)
FOREGROUND = rectangle(15, 36, 21, 46) | rectangle(14, 31, 38, 38) | rectangle(34, 32, 74, 35) | \
    rectangle(15, 15, 63, 23) | rectangle(29, 11, 38, 16) | rectangle(56, 11, 62, 16)
DECK_CUT = rectangle(27, 26, 31, 26)
BANK_CUT = rectangle(50, 32, 50, 35)
STADIUM_SHA = "088187fc649e8e90d0a07d52c8d6db7670db7a21a5bed458325d8775e87a9826"


def layout():
    w, h = SIZE
    floor = DECK | FOREGROUND
    return ["".join("X" if (x,y) in HOTEL | WHEEL else "W" if (x,y) in WATER else "D" if (x,y) in DECK else
                    "P" if (x,y) in floor and (x in (18,29,34,59) or y==33) else
                    "." if (x,y) in floor else "B" for x in range(w)) for y in range(h)]


def compile_fork(rows, proof, neighbor):
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "requires exact Kanto Outside palette")
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "Kanto Outside role drift")
    xy, dry, digest = model.render(rows, SIZE, ROLES, 1)
    w,h = SIZE
    check(all(r == "B" for (x,y),r in xy.items() if x in (0,w-1) or y in (0,h-1)) and
          xy[CAP["hotel"]] == xy[CAP["ferris_wheel"]] == "X", "all four approaches must stay capped")
    check({p for p,r in xy.items() if r == "X"} == HOTEL | WHEEL,
          "hotel and decorative Ferris wheel footprints must stay separate and inert")
    check({p for p,r in xy.items() if r == "W"} == WATER and {p for p,r in xy.items() if r == "D"} == DECK,
          "preserve the canal and its single dry hotel bridge")
    start = MARK["commercial_avenue"]
    walked = walk(start, dry)
    check(set(walked) == dry and set(MARK.values()) <= dry and all(
          p not in dry and sum(abs(a-b) for a,b in zip(p,MARK[k])) == 1 for k,p in CAP.items()),
          "all four closed approaches need dry standing points")
    check(CAP["hotel"][1] < min(y for _,y in DECK) and CAP["ferris_wheel"][0] > CAP["hotel"][0] and
          CAP["east_riverwalk"][1] > max(y for _,y in DECK) and CAP["east_riverwalk"][0] == w-1,
          "hotel across the canal, wheel east of hotel, riverwalk east on the near bank")
    over = walk(start, dry-BANK_CUT)
    past = walk(start, dry-DECK_CUT)
    check(DECK_CUT | BANK_CUT <= dry and MARK["hotel"] in over and MARK["ferris_wheel"] in over and
          MARK["east_riverwalk"] not in over and MARK["east_riverwalk"] in past and
          MARK["hotel"] not in past and MARK["ferris_wheel"] not in past,
          "riverwalk and hotel bridge must be independent routes from the junction")
    check(all(walk(MARK[k],dry)[start] == walked[MARK[k]] for k in CAP if k != "commercial_avenue"),
          "original dry segments must be reversible")
    check(neighbor["map_sha256"] == STADIUM_SHA and neighbor["lower_and_station_preserved"] and
          not neighbor["city_link_proven"] and neighbor["closed_approaches"] == 3 and
          neighbor["transfers"] == neighbor["events"] == 0, "preserve prior exact Wyndon district and station work")
    return {"marker": "MAPID_GALAR_B08D_RONDELANDS_RIVERWALK_FORK_SOURCE_OK",
            "city_reference_only": CITY_ID, "hotel_map_id": None, "size": SIZE, "dry": len(dry),
            "dry_landmarks": len(MARK), "closed_approaches": len(CAP), "bridge_tiles": len(DECK),
            "inert_canal_tiles": len(WATER), "fork_independent": True, "prior_districts_preserved": True,
            "dry_steps_each_way": {k: walked[MARK[k]] for k in CAP if k != "commercial_avenue"},
            "interior_modeled": False, "monorail": False, "ferris_ride": False, "city_link_verified": False,
            "events": 0, "transfers": 0, "new_ids": 0, "native": False, "installed": False, "map_sha256": digest}


def prior(proof):
    return stadium.compile_forecourt(stadium.layout(), proof, stadium.prior(proof))


def reservations(reg,cat):
    stadium.reservations(reg,cat)
    names = set(reg["maps"]) | {m["key"] for m in cat["maps"]}
    check(not any("galar" in k and "rondelands" in k for k in names),
          "the distinct hotel study may not allocate an ID")


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = read("galar_route05_source_roles.json")
        cls.prior = prior(cls.proof)

    def compile(self, r):
        return compile_fork(r, self.proof, self.prior)

    def test_fork_is_real_local_geometry_without_transfers(self):
        a = self.compile(layout())
        self.assertEqual(a, self.compile(layout()))
        self.assertEqual((a["closed_approaches"], a["events"], a["transfers"]), (4,0,0))
        self.assertTrue(a["fork_independent"])
        self.assertFalse(a["interior_modeled"] or a["monorail"] or a["ferris_ride"])

    def test_neither_frontages_nor_outside_connections_can_open(self):
        for p in CAP.values():
            r = layout()
            coast.change(r,p,".")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "must stay capped"):
                self.compile(r)

    def test_no_second_bridge_or_dry_water(self):
        r = layout()
        coast.change(r,(35,27),"D")
        with self.assertRaisesRegex(ValueError, "single dry hotel bridge"):
            self.compile(r)

    def test_reject_detour_around_the_south_bank_fork(self):
        r = layout()
        for x in range(47, 54):
            coast.change(r,(x,36),".")
        with self.assertRaisesRegex(ValueError, "independent routes"):
            self.compile(r)

    def test_preserve_previous_verified_districts(self):
        p = deepcopy(self.prior)
        p["lower_and_station_preserved"] = False
        with self.assertRaisesRegex(ValueError, "preserve prior exact"):
            compile_fork(layout(),self.proof,p)

    def test_no_separate_hotel_map_id(self):
        reg,cat=read("extended_registry.json"),read("galar_lab_candidate.json")
        reservations(reg,cat)
        reg["maps"]["galar:swsh:rose_of_the_rondelands"]={"id":7099,"state":"reserved","owner":"galar"}
        with self.assertRaisesRegex(ValueError, "may not allocate"):
            reservations(reg,cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    proof=read("galar_route05_source_roles.json")
    print(json.dumps(compile_fork(layout(),proof,prior(proof)),sort_keys=True))
    unittest.main(verbosity=2)
