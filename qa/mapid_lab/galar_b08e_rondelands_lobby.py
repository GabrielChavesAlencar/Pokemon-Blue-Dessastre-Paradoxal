"""B08e Rose of the Rondelands lobby, one public floor; isolated source QA.

Game capture of reception and ornamentation:
https://eternia.fr/public/media/eb/screens/soluce/462.jpg
Gameplay inside the hotel starts at 20:30:
https://www.youtube.com/watch?v=U1CeBtc83PE&t=1230s
Independent gameplay diary and geography corroborate the mosaic, hall, two
lounges and fixed lift frontage:
https://sloth-studio.net/game/12853/
https://bulbapedia.bulbagarden.net/wiki/Wyndon#Rose_of_the_Rondelands
Original grid only; marked floor surface is neutral, not a copy of the mosaic.
No room level, floor transfer, check-in service, quest, dialogue, JPG or sprite.
"""
from copy import deepcopy
import json
import unittest

import galar_b05e_ballonlea_stadium_shell as indoor
import galar_b06c_outer_spikemuth_sealed as coast
import galar_b06e_hotel_ionia_dry_shells as roles
import galar_b07a_spikemuth_dry_alley as model
import galar_b08d_rondelands_riverwalk_fork as west
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import walk
from galar_postwick_pilot import check
from galar_route05 import read

SIZE = (65, 44)
EXTERIOR_SHA = "64138f2fe153fcf3f0b7c80db2c0a1807efe3155506a6ae4977e3a9727544ac2"
CAP = {"city": (32, 43), "reception": (32, 8), "lift_frontage": (41, 10)}
MARK = {"city": (32, 42), "reception": (32, 9), "lift_frontage": (41, 11),
        "mosaic_center": (32, 28), "west_lounge": (10, 23), "east_lounge": (54, 23),
        "hall_center": (32, 16), "north_hall": (33, 12), "south_hall": (32, 37)}
MOSAIC_BLANK = rectangle(29, 26, 35, 30)
HALL = rectangle(21, 11, 43, 38) | rectangle(30, 9, 34, 11) | rectangle(29, 37, 35, 42)
WEST = rectangle(6, 18, 19, 30)
EAST = rectangle(45, 18, 58, 30)
WEST_CUT = rectangle(20, 22, 20, 24)
EAST_CUT = rectangle(44, 22, 44, 24)
COLUMNS = {(24, y) for y in (15, 21, 31)} | {(40, y) for y in (15, 21, 31)}
TRIM = COLUMNS | rectangle(10, 19, 15, 19) | rectangle(50, 19, 55, 19) | \
    ((rectangle(28, 8, 36, 8) | rectangle(38, 10, 43, 10)) - set(CAP.values()))
FLOOR = (HALL | WEST | EAST | WEST_CUT | EAST_CUT) - TRIM


def layout():
    w,h = SIZE
    return ["".join("." if (x,y) in FLOOR else "T" if (x,y) in TRIM else "B"
                    for x in range(w)) for y in range(h)]


def compile_lobby(rows, kanto, old):
    roles.check_roles(kanto)
    xy, dry, digest = model.render(rows, SIZE, indoor.ROLE, 3)
    w,h = SIZE
    check(all(xy[p] == "B" for p in CAP.values()) and
          all(r == "B" for (x,y),r in xy.items() if x in (0,w-1) or y in (0,h-1)),
          "street, lift frontage and desk must stay closed")
    check({p for p,r in xy.items() if r == "T"} == TRIM and MOSAIC_BLANK <= dry and not COLUMNS & dry,
          "fixed columns, lounge furniture and neutral mosaic floor must remain distinct")
    check(dry == FLOOR and all(sum(abs(a-b) for a,b in zip(p,MARK[k])) == 1 for k,p in CAP.items()),
          "exact single-floor plan only; each frontage needs a dry stance")
    start = MARK["city"]
    there = walk(start, dry)
    check(set(there) == dry and set(MARK.values()) <= dry, "main hall and both lounges must stay connected in one room")
    steps = {}
    for k, cut, other in (("west_lounge", WEST_CUT, "east_lounge"), ("east_lounge", EAST_CUT, "west_lounge")):
        reduced = walk(start, dry-cut)
        target = MARK[k]
        check(cut <= dry and target not in reduced and MARK[other] in reduced and MARK["reception"] in reduced and
              there[target] == walk(target, dry)[start], "two waiting lounges must remain independent on the one floor")
        steps[k] = there[target]
    check(old["map_sha256"] == EXTERIOR_SHA and old["hotel_map_id"] is None and old["closed_approaches"] == 4 and
          old["prior_districts_preserved"] and not old["city_link_verified"] and not old["interior_modeled"] and
          old["events"] == old["transfers"] == 0, "western riverwalk and hotel exterior must stay untouched and sealed")
    return {"marker": "MAPID_GALAR_B08E_RONDELANDS_ONE_FLOOR_LOBBY_SOURCE_OK", "size": SIZE, "lobby_id": None,
            "floors_modeled": 1, "waiting_lounges": 2, "lounge_steps_each_way": steps,
            "dry": len(dry), "dry_marks": len(MARK), "capped_stances": len(CAP),
            "fixed_columns": len(COLUMNS), "neutral_mosaic_floor_tiles": len(MOSAIC_BLANK),
            "street_to_reception_steps": there[MARK["reception"]], "street_to_lift_stance_steps": there[MARK["lift_frontage"]],
            "mosaic_asset": False, "lift_service": False, "check_in": False, "guest_floors": False,
            "story": False, "exterior_seam": False, "new_ids": 0, "transfers": 0, "events": 0, "native": False,
            "installed": False, "map_sha256": digest}


def prior():
    p = read("galar_route05_source_roles.json")
    return west.compile_fork(west.layout(), p, west.prior(p))


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.other = prior()
        cls.proof = indoor.role_observation()

    def compile(self, rows):
        return compile_lobby(rows, self.proof, self.other)

    def test_one_public_floor_not_a_hotel_ionia_clone(self):
        r = self.compile(layout())
        self.assertEqual(r, self.compile(layout()))
        self.assertEqual((r["floors_modeled"], r["waiting_lounges"], r["new_ids"], r["transfers"]), (1, 2, 0, 0))
        self.assertFalse(r["lift_service"] or r["mosaic_asset"] or r["exterior_seam"] or r["guest_floors"])

    def test_room_services_and_exterior_never_open(self):
        for p in CAP.values():
            rows = layout()
            coast.change(rows,p,".")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "must stay closed"):
                self.compile(rows)

    def test_do_not_turn_mosaic_into_obstacle_or_columns_into_floor(self):
        for p,t in (((32,28),"B"), ((24,15),".")):
            rows = layout()
            coast.change(rows,p,t)
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "remain distinct"):
                self.compile(rows)

    def test_no_extra_annex_or_lounge_connection(self):
        rows = layout()
        coast.change(rows,(20,20),".")
        with self.assertRaisesRegex(ValueError, "exact single-floor"):
            self.compile(rows)

    def test_exterior_is_pinned_and_remains_unlinked(self):
        a = deepcopy(self.other)
        a["city_link_verified"] = True
        with self.assertRaisesRegex(ValueError, "stay untouched"):
            compile_lobby(layout(),self.proof,a)

    def test_no_interior_id(self):
        reg,cat=read("extended_registry.json"),read("galar_lab_candidate.json")
        west.reservations(reg,cat)
        reg["maps"]["galar:swsh:rondelands_lobby"]={"id":7099,"owner":"galar","state":"reserved"}
        with self.assertRaisesRegex(ValueError, "may not allocate"):
            west.reservations(reg,cat)


if __name__ == "__main__":
    west.reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    print(json.dumps(compile_lobby(layout(),indoor.role_observation(),prior()),sort_keys=True))
    unittest.main(verbosity=2)
