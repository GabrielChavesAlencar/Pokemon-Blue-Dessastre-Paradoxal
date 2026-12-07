"""B06h original dry Route 9 Tunnel corridor, source QA only.

The in-game screens show a straight manufactured passage with rows of railings:
https://www.pokepedia.fr/Tunnel_de_la_Route_9
https://wiki.pokemoncentral.it/Tunnel_Percorso_9
https://www.youtube.com/watch?v=KGQmfOhj1dc
West goes toward Route 7, east toward Outer Spikemuth, with story access handled
elsewhere: https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-gym-challenge-part-2/route-7-part-2
Original Kanto indoor geometry; no console screenshots or game assets copied.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import walk
import galar_b05e_ballonlea_stadium_shell as interior
import galar_b06a_route07_sealed as route07
import galar_b06c_outer_spikemuth_sealed as coast
import galar_b06e_hotel_ionia_dry_shells as hotel
import galar_b06g_route09_dry_bridge as route09
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7030, (48, 17)
R09_SHA = "6e578b58a9e12e2504583a21812829b5286d0e22cb6dcfc8ed97977484eb87b2"
COAST_SHA = "f1bfc50b91861879b15707af177d22f3a040ec41413a5a0a98411ebe28724d96"
CAPS = {"route07": (0, 8), "outer_spikemuth": (47, 8)}
STANDS = {"route07": (1, 8), "outer_spikemuth": (46, 8),
          "west_walk": (5, 8), "east_walk": (42, 8), "mid_walk": (24, 8)}
FLOOR = rectangle(1, 7, 46, 9)
RAILS = rectangle(4, 6, 43, 6) | rectangle(4, 10, 43, 10)


def layout():
    w, h = SIZE
    return ["".join("." if (x, y) in FLOOR else "T" if (x, y) in RAILS else "B"
                    for x in range(w)) for y in range(h)]


def compile_corridor(rows, indoor, northern, outer):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= interior.ROLE.keys() for row in rows),
          "unexpected dry tunnel geometry")
    xy = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(xy[p] == "B" for p in CAPS.values()) and
          all(tile == "B" for (x, y), tile in xy.items() if x in (0, w-1) or y in (0, h-1)),
          "both tunnel mouths and the outside rim must remain sealed")
    check({p for p, role in xy.items() if role == "T"} == RAILS,
          "the two inert rails must stay either side of the straight walkway")
    hotel.check_roles(indoor)
    flags = [0] * 761
    for tile, mask, _ in interior.ROLE.values():
        flags[tile] = mask
    tiles = [interior.ROLE[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    west, east = STANDS["route07"], STANDS["outer_spikemuth"]
    there, back = walk(west, dry), walk(east, dry)
    check(dry == FLOOR == set(there) == set(back) and set(STANDS.values()) <= dry and
          there[east] == back[west] == east[0]-west[0],
          "expected one straight dry corridor, no side room or bypass")
    for x in (4, 12, 24, 36, 43):
        cut = rectangle(x, 7, x, 9)
        check(east not in walk(west, dry-cut) and west not in walk(east, dry-cut),
              "no second tunnel lane may bypass a complete three-tile cut")
    check(CAPS["route07"] == (west[0]-1, west[1]) and CAPS["outer_spikemuth"] == (east[0]+1, east[1]),
          "west faces R07 and east faces the separate Outer Spikemuth candidate")
    check(northern["map_sha256"] == R09_SHA and northern["blocked_thresholds"] == 2 and
          not northern["bay_sector_mapped"] and not northern["water_mode_enabled"] and
          outer["map_sha256"] == COAST_SHA and outer["route07_tunnel_cap_unchanged"] and
          not outer["tunnel_interior_mapped"] and northern["transfers"] == outer["transfers"] == 0,
          "north R09 bayward seal and both prior tunnel approaches must remain exact and inactive")
    # The authentic east exit is not the north-facing cap in the legacy coast
    # source candidate. This is an explicit non-match, not a rotated transfer.
    check(coast.CAPS["late_tunnel"] == (coast.MARKS["late_tunnel"][0], coast.MARKS["late_tunnel"][1]-1),
          "outer Spikemuth's older cap must not be silently realigned here")
    raw = map_bytes(w, h, tiles, 3)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"], a["@tileset_id"]) == (w, h, 3) and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "tunnel three-layer round trip failed")
    return {"marker": "MAPID_GALAR_B06H_ROUTE09_TUNNEL_DRY_SOURCE_OK", "size": SIZE, "reference_map_id": MID,
            "dry": len(dry), "inert_rail_cells": len(RAILS), "dry_landmarks": len(STANDS),
            "steps_each_direction": there[east], "sealed_mouths": 2, "west_side": "R07",
            "east_side": "Outer Spikemuth", "outer_legacy_cap_needs_review": True,
            "bayward_route09_unchanged": True, "story_gate_implemented": False, "world_seam_verified": False,
            "new_ids": 0, "transfers": 0, "events": 0, "installed": False, "native": False,
            "map_sha256": sha256(raw).hexdigest()}


def neighbor_receipts():
    roles = read("galar_route05_source_roles.json")
    return (route09.compile_approach(route09.layout(), roles, route09.verified_city(roles)),
            coast.compile_approach(coast.layout(), roles, route07.layout()))


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = interior.role_observation()
        cls.north, cls.outer = neighbor_receipts()

    def test_authentic_straight_dry_corridor_remains_inert(self):
        a = compile_corridor(layout(), self.proof, self.north, self.outer)
        self.assertEqual(a, compile_corridor(layout(), self.proof, self.north, self.outer))
        self.assertEqual((a["dry"], a["steps_each_direction"], a["sealed_mouths"]), (138, 45, 2))
        self.assertTrue(a["outer_legacy_cap_needs_review"])
        self.assertFalse(a["world_seam_verified"] or a["story_gate_implemented"])

    def test_no_mouth_can_open(self):
        for p in CAPS.values():
            rows = layout()
            coast.change(rows, p, ".")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "must remain sealed"):
                compile_corridor(rows, self.proof, self.north, self.outer)

    def test_rails_are_not_walkable(self):
        rows = layout()
        coast.change(rows, (24, 6), ".")
        with self.assertRaisesRegex(ValueError, "inert rails"):
            compile_corridor(rows, self.proof, self.north, self.outer)

    def test_no_side_room_or_secondary_exit(self):
        rows = layout()
        coast.change(rows, (2, 6), ".")
        with self.assertRaisesRegex(ValueError, "no side room"):
            compile_corridor(rows, self.proof, self.north, self.outer)

    def test_refuse_native_role_drift(self):
        changed = deepcopy(self.proof)
        changed["slots"]["trim"]["directions_mask"] = 0
        with self.assertRaisesRegex(ValueError, "Interior role"):
            compile_corridor(layout(), changed, self.north, self.outer)

    def test_refuse_bay_open_or_legacy_coast_rewire(self):
        n, o = deepcopy(self.north), deepcopy(self.outer)
        n["bay_sector_mapped"] = True
        with self.assertRaisesRegex(ValueError, "remain exact and inactive"):
            compile_corridor(layout(), self.proof, n, self.outer)
        o["route07_tunnel_cap_unchanged"] = False
        with self.assertRaisesRegex(ValueError, "remain exact and inactive"):
            compile_corridor(layout(), self.proof, self.north, o)


if __name__ == "__main__":
    reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
    hotel.identity_free(reg, cat)
    coast.reservations(reg, cat)
    print(json.dumps(compile_corridor(layout(), interior.role_observation(), *neighbor_receipts()), sort_keys=True))
    unittest.main(verbosity=2)
