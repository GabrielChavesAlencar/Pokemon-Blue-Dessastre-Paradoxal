"""B06e original Hotel Ionia interior approach geometry (never mounted).

References for the observed game layout only:
https://www.youtube.com/watch?v=T5oac4sx7e4
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-gym-challenge-part-2/circhester/
https://bulbapedia.bulbagarden.net/wiki/Circhester#Hotel_Ionia

Two mirrored buildings, each with a lobby, a lift and one upper corridor with
four room thresholds. Grid dimensions, tile choices and coordinates are original
on verified Kanto tiles. Not a copy of a source map, film, sprites or rooms.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, walk
import galar_b05e_ballonlea_stadium_shell as interior
import galar_b06a_route07_sealed as route07
import galar_b06b_route08_ruins as route08
import galar_b06c_outer_spikemuth_sealed as outer
import galar_b06d_circhester_architecture as exterior
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

SIZE = (36, 23)
CITY_SHA = "22d01c3e3765093ee33733398ddce00c2f42060c0572863394b67fa233c82768"
ROOMS = ((5, 4), (13, 4), (22, 4), (30, 4))
LOBBY = rectangle(5, 10, 30, 18) | rectangle(16, 18, 19, 21) | rectangle(5, 6, 7, 11)
HALL = rectangle(3, 9, 32, 12) | rectangle(5, 10, 7, 17) | set().union(
    *(rectangle(x-1, y+1, x+1, 9) for x, y in ROOMS))
SCOPES = ("west_lobby", "west_hall", "east_lobby", "east_hall")


def mirror(p):
    return SIZE[0] - 1 - p[0], p[1]


def identity_free(reg, cat):
    exterior.reservations(reg, cat)
    def hotel_key(k):
        k = k.lower()
        return "galar" in k and ("ionia" in k or ("circhester" in k and "hotel" in k))
    check(not any(hotel_key(k) for k in reg["maps"]) and
          not any(hotel_key(m["key"]) for m in cat["maps"]),
          "no Hotel Ionia floor ID may be allocated in this isolated QA")


def grid(scope):
    hall = scope.endswith("hall")
    floor = HALL if hall else LOBBY
    trim = rectangle(1, 1, 34, 1)
    points = {"lift": (6, 18) if hall else (6, 5)}
    marks = {"lift": (6, 17) if hall else (6, 6)}
    if hall:
        for i, p in enumerate(ROOMS, 1):
            points[f"room_{i}"] = p
            marks[f"room_{i}"] = (p[0], p[1]+1)
    else:
        points["street"] = (17, 22)
        marks["street"] = (17, 21)
    if scope.startswith("east"):
        floor = {mirror(p) for p in floor}
        points = {k: mirror(p) for k, p in points.items()}
        marks = {k: mirror(p) for k, p in marks.items()}
    w, h = SIZE
    rows = ["".join("." if (x, y) in floor else "T" if (x, y) in trim else "B"
                    for x in range(w)) for y in range(h)]
    return rows, points, marks, floor


def layout():
    return {scope: grid(scope)[0] for scope in SCOPES}


def check_roles(proof):
    check((proof["classification"], proof["frlg_archive"], proof["palette_role"],
           proof["donor_tileset_index"], proof["donor_sheet"], proof["verified_members"]) ==
          ("recorded_author_table_observation_not_mounted", AUTHOR_ARCHIVE_SHA, "7",
           3, "Interior general", interior.MEMBERS) and proof["map_id"] is None and
          proof["portal"] is None and not proof["installation"], "exact source observation required")
    expected = {name: {"id": tile, "directions_mask": mask, "priority": priority}
                for name, (tile, mask, priority) in zip(("floor", "wall", "trim"), interior.ROLE.values())}
    check(proof["slots"] == expected, "verified Kanto Interior role changed")


def compile_hotel(rows, proof, prior, outside):
    check(set(rows) == set(SCOPES), "exactly two separate mirrored wings with two floors each")
    check_roles(proof)
    flags = [0] * 761
    for tile, mask, _ in interior.ROLE.values():
        flags[tile] = mask
    w, h = SIZE
    results = {}
    for scope in SCOPES:
        actual = rows[scope]
        _, caps, marks, floor = grid(scope)
        check(len(actual) == h and all(len(row) == w and set(row) <= interior.ROLE.keys() for row in actual),
              "invalid interior symbols/dimensions")
        check(all(actual[y][x] == "B" for x, y in caps.values()) and
              all(tile != "." for y, row in enumerate(actual) for x, tile in enumerate(row)
                  if x in (0, w-1) or y in (0, h-1)), "every door, lift and exterior threshold must stay closed")
        tiles = [interior.ROLE[tile][0] for row in actual for tile in row] + [0] * (2*w*h)
        dry = dry_cells(w, h, tiles, flags)
        start = marks["lift"]
        there = walk(start, dry)
        check(dry == floor == set(there) and set(marks.values()) <= dry,
              "exact isolated dry geometry required without a bypass")
        check(all(p not in dry and sum(abs(a-b) for a, b in zip(p, marks[k])) == 1 for k, p in caps.items()),
              "each closed threshold must have adjacent dry standing room")
        steps = {}
        for name, p in marks.items():
            if name != "lift":
                check(there[p] == walk(p, dry)[start], "expected reversible dry approach to the closed door")
                steps[name] = there[p]
        raw = map_bytes(w, h, tiles, 3)
        parsed = loads(raw)
        a = parsed.attrs
        check(parsed.name == "RPG::Map" and (a["@width"], a["@height"], a["@tileset_id"]) == (w, h, 3) and
              a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and
              not a["@autoplay_bgs"] and table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)),
              "exact Kanto interior round trip without game objects failed")
        results[scope] = {"dry": len(dry), "caps": len(caps), "local_steps_each_way": steps,
                          "hash": sha256(raw).hexdigest()}
    for floor in ("lobby", "hall"):
        west, east = f"west_{floor}", f"east_{floor}"
        check([line[::-1] for line in rows[west]] == rows[east] and
              results[west]["local_steps_each_way"] == results[east]["local_steps_each_way"],
              "east layouts must mirror west, with consistent local approach lengths")
    city = exterior.compile_plaza(prior, outside, route08.layout(), outer.layout(), route07.layout())
    check(city["map_sha256"] == CITY_SHA and city["sealed"] == 4 and city["transfers"] == 0 and
          city["hotel_frontages"] == 1 and city["complete_outdoor_map"] is False,
          "preserve provisional exterior without claiming two authentic entrances")
    return {"marker": "MAPID_GALAR_B06E_HOTEL_IONIA_MIRRORED_DRY_SHELLS_OK", "size": SIZE, "floors": results,
            "layout_only": True, "lift_transfers_enabled": False, "room_interiors": 0, "id_assignments": 0,
            "events": 0, "transfers": 0, "installed": False, "native": False,
            "exterior_linked": False, "exterior_two_frontages_unresolved": True}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), interior.role_observation()
        self.prior, self.outside = exterior.layout(), read("galar_route05_source_roles.json")

    def compile(self):
        return compile_hotel(self.rows, self.proof, self.prior, self.outside)

    def test_two_mirrored_geometry_pairs_are_deterministic(self):
        r = self.compile()
        self.assertEqual(r, self.compile())
        self.assertEqual((len(r["floors"]), sum(x["caps"] for x in r["floors"].values())), (4, 14))
        self.assertEqual((r["id_assignments"], r["room_interiors"], r["events"], r["transfers"]), (0, 0, 0, 0))
        self.assertTrue(r["exterior_two_frontages_unresolved"])
        self.assertFalse(r["exterior_linked"] or r["lift_transfers_enabled"])

    def test_reject_each_of_fourteen_open_thresholds(self):
        for scope in SCOPES:
            for p in grid(scope)[1].values():
                with self.subTest(scope=scope, point=p), self.assertRaisesRegex(ValueError, "must stay closed"):
                    self.rows = layout()
                    outer.change(self.rows[scope], p, ".")
                    self.compile()

    def test_reject_bypassing_a_room_or_adding_a_floor(self):
        outer.change(self.rows["west_hall"], (2, 10), ".")
        with self.assertRaisesRegex(ValueError, "without a bypass"):
            self.compile()
        self.rows = layout()
        self.rows["basement"] = self.rows["west_hall"]
        with self.assertRaisesRegex(ValueError, "exactly two"):
            self.compile()

    def test_reject_fake_interior_passability(self):
        self.proof = deepcopy(self.proof)
        self.proof["slots"]["wall"]["directions_mask"] = 0
        with self.assertRaisesRegex(ValueError, "Interior role"):
            self.compile()

    def test_no_claim_of_a_new_exterior_geometry_or_connection(self):
        p = exterior.MARKS["route09"]
        outer.change(self.prior, p, ",")
        with self.assertRaisesRegex(ValueError, "preserve provisional exterior"):
            self.compile()

    def test_refuse_hotel_floor_reservation(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        identity_free(reg, cat)
        reg["maps"]["galar:swsh:hotel_ionia_west_lobby"] = {"id": 7099, "state": "reserved", "owner": "galar"}
        with self.assertRaisesRegex(ValueError, "no Hotel Ionia floor ID"):
            identity_free(reg, cat)


if __name__ == "__main__":
    identity_free(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_hotel(layout(), interior.role_observation(), exterior.layout(),
                                   read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
