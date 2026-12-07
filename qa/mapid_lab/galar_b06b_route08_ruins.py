"""Original R08 dry-ruins sector with separate, sealed Steamdrift threshold.

GD02/GD05 distinguish the ruin steps from snowy Steamdrift Way before
Circhester. This is an adaptation with local authored coordinates, not a
copied layout, active link, or proof of snow and traversal mechanics.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b06a_route07_sealed as route07
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7018, (59, 45)
R07_SHA = "f3420cc922ea614a42a1651c2af7edba05d9b34d0e729c7db9544f02207f0c9a"
ROLES = {".": (385, 0, 0), ",": (386, 0, 0), "P": (484, 0, 0),
         "B": (808, 15, 0), "X": (1668, 15, 0)}
IDENTITIES = (
    (7008, "galar:swsh:circhester", "Circhester", "C09"),
    (7017, "galar:swsh:route_07", "Rota 7", "R07"),
    (7018, "galar:swsh:route_08", "Rota 8", "R08"),
)
CAPS = {"route07": (0, 34), "steamdrift": (46, 0)}
MARKS = {"route07": (1, 34), "lower_wall_view": (8, 35), "first_step": (20, 29),
         "ruins_west": (23, 22), "ruins_east": (36, 22), "north_walk": (29, 16),
         "south_walk": (29, 26), "upper_step": (40, 15), "overlook": (48, 5), "steamdrift": (46, 1)}
LOWER_STAIR = rectangle(19, 29, 21, 29)
UPPER_STAIR = rectangle(39, 15, 41, 15)
PILLAR = rectangle(28, 17, 31, 24)
RUINS = PILLAR | rectangle(9, 31, 13, 36) | rectangle(33, 7, 37, 10)
NORTH_LOOP_CUT = {(29, 16)}
SOUTH_LOOP_CUT = rectangle(29, 25, 29, 28)


def reservations(registry, catalogue):
    route07.validate_reservations(registry, catalogue)
    index = registry["maps"]
    for mid, key, name, code in IDENTITIES:
        check([k for k, v in index.items() if v.get("id") == mid] == [key] and
              index[key]["owner"] == "galar" and index[key]["state"] == "reserved" and
              [r for r in catalogue["maps"] if r["key"] == key or r["id"] == mid] ==
              [{"id": mid, "key": key, "name": name, "source_code": code, "state": "reference_only"}],
              "requires exact reference-only Route 8 reservations")
    check(not any("steamdrift" in key.lower() for key in index) and
          not any("steamdrift" in row["key"].lower() for row in catalogue["maps"]),
          "a separate Steamdrift ID would need explicit new review")


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]

    def paint(points, role):
        for x, y in points:
            check(0 < x < w-1 and 0 < y < h-1, "authored ruins must not touch the rim")
            rows[y][x] = "," if role == "." and (x+2*y) % 3 == 0 else role

    paint(rectangle(1, 30, 55, 40) | rectangle(9, 16, 50, 28) |
          rectangle(26, 2, 53, 14) | rectangle(45, 1, 47, 2), ".")
    paint(rectangle(1, 34, 8, 35) | rectangle(7, 37, 21, 38) |
          rectangle(19, 27, 21, 37) | rectangle(20, 26, 40, 27) |
          rectangle(20, 16, 23, 26) | rectangle(22, 16, 40, 16) |
          rectangle(39, 14, 41, 26) | rectangle(39, 5, 47, 14) |
          rectangle(45, 1, 47, 5), "P")
    paint(LOWER_STAIR | UPPER_STAIR, "P")
    paint(RUINS, "X")
    return ["".join(row) for row in rows]


def sealed_previous_pair(rows07, proof, dry):
    prior = route07.compile_route(rows07, proof)
    check(prior["map_sha256"] == R07_SHA and prior["reference_map_id"] == 7017 and
          not prior["installed"] and prior["events"] == prior["transfers"] == 0,
          "must preserve exact prior Route 7 dry geometry")
    cap, stand = route07.CAPS["route08"], route07.MARKS["route08"]
    check(cap == (route07.SIZE[0]-1, stand[1]) and stand[0] == cap[0]-1 and
          rows07[cap[1]][cap[0]] == "B" and CAPS["route07"] == (0, MARKS["route07"][1]) and
          MARKS["route07"][0] == 1 and MARKS["route07"] in dry and CAPS["route07"] not in dry,
          "opposed authored approaches must remain capped")
    return {"reference_map_ids": [7017, MID], "local_facing": ["east", "west"],
            "world_alignment_verified": False, "enabled": False}


def compile_ruins(rows, proof, rows07):
    w, h = SIZE
    check(len(rows) == h and all(len(r) == w and set(r) <= ROLES.keys() for r in rows),
          "invalid authored ruin grid")
    xy = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[p] == "B" for p in CAPS.values()), "outer rim and Steamdrift approach must stay sealed")
    check({p for p, role in xy.items() if role == "X"} == RUINS, "inert ruins footprints must stay intact")
    check(proof["palette_slot"] == 1 and proof["archive_sha256"] == AUTHOR_ARCHIVE_SHA and
          proof["receipt"]["atlas_sha256"] == OUTSIDE_SHA, "wrong recorded Kanto Outside source")
    flags = [0] * (max(tile for tile, _, _ in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "recorded native tile role changed")
        flags[tile] = mask
    tiles = [ROLES[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    check(dry == {p for p, role in xy.items() if not ROLES[role][1]},
          "native dry tiles disagree with the authored ruins")
    start, finish = MARKS["route07"], MARKS["steamdrift"]
    there, back = walk(start, dry), walk(finish, dry)
    check(set(there) == set(back) == dry and set(MARKS.values()) <= dry and there[finish] == back[start],
          "dry landmark or return path disconnected")
    for y, gap in ((29, LOWER_STAIR), (15, UPPER_STAIR)):
        check({p for p in dry if p[1] == y} == gap and finish not in walk(start, dry-gap) and
              start not in walk(finish, dry-gap), "a dry shortcut bypasses a required three-tile stair")
    check({p for p in dry if p[0] == 29 and 16 <= p[1] <= 28} == NORTH_LOOP_CUT | SOUTH_LOOP_CUT and
          finish not in walk(start, dry - NORTH_LOOP_CUT - SOUTH_LOOP_CUT), "third ruin bypass around the central wall")
    routes = {}
    for name, other in (("north", SOUTH_LOOP_CUT), ("south", NORTH_LOOP_CUT)):
        local = dry - other
        along, return_ = walk(start, local), walk(finish, local)
        check(finish in along and start in return_ and along[finish] == return_[start],
              "each ruin bypass must be reversible without using the other")
        routes[name] = along[finish]
    pair = sealed_previous_pair(rows07, proof, dry)
    check(CAPS["steamdrift"] == (MARKS["steamdrift"][0], MARKS["steamdrift"][1]-1) and
          CAPS["steamdrift"] not in dry, "snowward dry threshold must remain closed")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    attrs = parsed.attrs
    check(parsed.name == "RPG::Map" and (attrs["@width"], attrs["@height"]) == SIZE and
          attrs["@tileset_id"] == 1 and attrs["@events"] == {} and attrs["@encounter_list"] == [] and
          not attrs["@autoplay_bgm"] and not attrs["@autoplay_bgs"] and
          table_values(attrs["@data"]) == ((3, w, h, 3), tuple(tiles)), "exact three-layer ruin round trip failed")
    return {"marker": "MAPID_GALAR_B06B_ROUTE08_DRY_RUINS_SOURCE_OK", "reference_map_id": MID,
            "size": SIZE, "connected_dry_tiles": len(dry), "dry_landmarks": len(MARKS),
            "dry_steps_each_direction": there[finish], "steps_by_ruin_branch": routes,
            "inert_ruin_cells": len(RUINS), "required_stair_widths": [len(LOWER_STAIR), len(UPPER_STAIR)],
            "blocked_thresholds": len(CAPS), "route07_pair": pair, "steamdrift_built": False,
            "steamdrift_new_map_id": None, "snow_or_direct_circhester_crossing": False,
            "new_ids": 0, "events": 0, "transfers": 0, "native": False, "installed": False,
            "map_sha256": sha256(raw).hexdigest()}


def change(rows, point, tile):
    x, y = point
    old = rows[y]
    rows[y] = old[:x] + tile + old[x+1:]


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.prior, self.proof = layout(), route07.layout(), read("galar_route05_source_roles.json")

    def test_dry_stairs_and_two_reversible_ruin_routes(self):
        result = compile_ruins(self.rows, self.proof, self.prior)
        self.assertEqual(result, compile_ruins(layout(), self.proof, route07.layout()))
        self.assertEqual(set(result["steps_by_ruin_branch"]), {"north", "south"})
        self.assertEqual((result["required_stair_widths"], result["blocked_thresholds"]), ([3, 3], 2))
        self.assertFalse(result["steamdrift_built"] or result["route07_pair"]["enabled"])

    def test_refuse_opening_any_terminal(self):
        for p in CAPS.values():
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, "stay sealed"):
                self.rows = layout()
                change(self.rows, p, "P")
                compile_ruins(self.rows, self.proof, self.prior)

    def test_reject_stair_bypass_or_ruin_hole(self):
        for p, err in (((23, 29), "required three-tile stair"), ((29, 21), "ruins footprints")):
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, err):
                self.rows = layout()
                change(self.rows, p, "P")
                compile_ruins(self.rows, self.proof, self.prior)

    def test_preserve_preceding_exact_route_or_blocked_cap(self):
        at = route07.MARKS["west_verge"]
        x, y = at
        original = self.prior[y][x]
        change(self.prior, at, "," if original != "," else "P")
        with self.assertRaisesRegex(ValueError, "exact prior Route 7"):
            compile_ruins(self.rows, self.proof, self.prior)
        self.prior = route07.layout()
        change(self.prior, route07.CAPS["route08"], "P")
        with self.assertRaisesRegex(ValueError, "stay sealed"):
            compile_ruins(self.rows, self.proof, self.prior)

    def test_no_unverified_native_passage_override(self):
        bad = deepcopy(self.proof)
        bad["roles"]["1668"][0] = 0
        with self.assertRaisesRegex(ValueError, "native tile role"):
            compile_ruins(self.rows, bad, self.prior)

    def test_no_invented_snow_slot_or_circhester_activation(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:route08_steamdrift"] = {"id": 7099, "owner": "galar", "state": "reserved"}
        with self.assertRaisesRegex(ValueError, "separate Steamdrift ID"):
            reservations(reg, cat)
        del reg["maps"]["galar:swsh:route08_steamdrift"]
        reg["maps"]["galar:swsh:circhester"]["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "Route 8 reservations"):
            reservations(reg, cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_ruins(layout(), read("galar_route05_source_roles.json"), route07.layout()), sort_keys=True))
    unittest.main(verbosity=2)
