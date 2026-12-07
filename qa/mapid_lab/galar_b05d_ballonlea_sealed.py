"""B05d original Ballonlea clearing and a sealed two-sided forest threshold.

GD02/GD05 identify a forest entrance, light landmarks and the one stadium
shared by Opal and her successor. These coordinates are authored locally,
not official or installed map geometry. Light proxies are inert scenery.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b05c_glimwood_sealed as forest
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7007, (56, 40)
FOREST_SHA = "7f7855e160fe0922a0fd4c817bb1f402a410e0ed20480bd58c49af079161c0b3"
ROLES = {".": (385, 0, 0), ",": (386, 0, 0), "P": (484, 0, 0),
         "B": (808, 15, 0), "#": (809, 15, 0), "X": (1668, 15, 0)}
MARKS = {"forest_landing": (1, 26), "plaza": (24, 24), "stadium_approach": (45, 7),
         "upper_forecourt": (39, 10), "stairs_base": (40, 18), "stairs_top": (40, 16),
         "south_west": (7, 30), "south_clearing": (20, 30),
         "meadow": (49, 26), "plaza_edge": (31, 20)}
CAPS = {"forest_landing": (0, 26), "stadium_approach": (45, 6)}
GLOW = {"south_west": (7, 31), "south_clearing": (20, 29),
        "meadow": (49, 25), "plaza_edge": (31, 19)}
OPTIONAL = rectangle(5, 29, 9, 32) | rectangle(18, 28, 22, 31) | \
           rectangle(47, 23, 51, 28) | rectangle(29, 18, 33, 21)
STAIRS = rectangle(39, 17, 41, 17)
STADIUM = rectangle(43, 4, 51, 6)
# Two decorative street accents, no enterable homes or extra doors.
FACADES = rectangle(10, 19, 14, 20) | rectangle(33, 30, 37, 31)


def layout():
    w, h = SIZE
    rows = [["#" if 0 < x < w-1 and 0 < y < h-1 and (x+y) % 2 else "B"
             for x in range(w)] for y in range(h)]

    def paint(points, role):
        for x, y in points:
            check(0 < x < w-1 and 0 < y < h-1, "draft cannot change the city rim")
            rows[y][x] = "," if role == "." and (x+2*y) % 3 == 0 else role

    paint(rectangle(1, 18, 44, 32) | rectangle(43, 21, 51, 28) | rectangle(37, 7, 50, 16), ".")
    paint(rectangle(1, 26, 41, 27) | rectangle(23, 24, 25, 27) |
          rectangle(39, 12, 41, 27) | rectangle(39, 10, 45, 12) |
          rectangle(44, 7, 46, 10) | rectangle(43, 26, 49, 27), "P")
    paint(STAIRS, "P")
    paint(STADIUM | FACADES | set(GLOW.values()), "X")
    return ["".join(row) for row in rows]


def sealed_pair(city_dry, forest_rows, proof):
    receipt = forest.compile_forest(forest_rows, proof)
    check(receipt["map_sha256"] == FOREST_SHA and receipt["reference_map_id"] == forest.MID and
          not receipt["installed"] and receipt["events"] == receipt["transfers"] == 0,
          "review the exact closed Glimwood source before matching thresholds")
    old_gate, old_land = forest.CAPS["ballonlea"], forest.LANDMARKS["ballonlea"]
    new_gate, new_land = CAPS["forest_landing"], MARKS["forest_landing"]
    check(old_gate == (forest.SIZE[0]-1, old_land[1]) and old_land[0] == old_gate[0]-1 and
          new_gate == (0, new_land[1]) and new_land[0] == 1 and
          new_land in city_dry and new_gate not in city_dry and
          forest_rows[old_gate[1]][old_gate[0]] == "B",
          "the opposed landings must face closed caps in both directions")
    return {"reference_map_ids": [forest.MID, MID], "local_facing": ["east", "west"],
            "opposed_caps_only": True, "world_alignment_verified": False,
            "bidirectional_transfer_created": False, "enabled": False}


def compile_city(rows, proof, forest_rows):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= ROLES.keys() for row in rows),
          "invalid authored city grid")
    xy = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)),
          "outer rim and the forest entrance must stay sealed")
    props = STADIUM | FACADES | set(GLOW.values())
    check({p for p, role in xy.items() if role == "X"} == props and CAPS["stadium_approach"] in STADIUM,
          "single stadium and light footprints must remain inert scenery")
    check(proof["palette_slot"] == 1 and proof["archive_sha256"] == AUTHOR_ARCHIVE_SHA and
          proof["receipt"]["atlas_sha256"] == OUTSIDE_SHA, "wrong recorded Kanto Outside source")
    flags = [0] * (max(t for t, _, _ in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "recorded native tile role changed")
        flags[tile] = mask
    cells = [ROLES[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, cells, flags)
    check(dry == {p for p, role in xy.items() if not ROLES[role][1]},
          "dry city draft disagrees with recorded Kanto masks")
    start, end = MARKS["forest_landing"], MARKS["stadium_approach"]
    there, back = walk(start, dry), walk(end, dry)
    check(set(there) == set(back) == dry and set(MARKS.values()) <= dry and there[end] == back[start],
          "dry city landmarks or return path disconnected")
    check(STAIRS <= dry and {p for p in dry if p[1] == 17} == STAIRS and
          end not in walk(start, dry - STAIRS) and start not in walk(end, dry - STAIRS),
          "no unreviewed shortcut to the stadium terrace")
    check(end in walk(start, dry - OPTIONAL) and start in walk(end, dry - OPTIONAL),
          "optional light clearings cannot be required for travel")
    check(all(cap not in dry and abs(cap[0]-MARKS[k][0]) + abs(cap[1]-MARKS[k][1]) == 1
              for k, cap in (CAPS | GLOW).items()), "each local standing point must face its inert marker")
    pair = sealed_pair(dry, forest_rows, proof)
    raw = map_bytes(w, h, cells, 1)
    model = loads(raw)
    a = model.attrs
    check(model.name == "RPG::Map" and (a["@width"], a["@height"]) == SIZE and a["@tileset_id"] == 1 and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(cells)), "exact three-layer city round trip failed")
    return {"marker": "MAPID_GALAR_B05D_BALLONLEA_SEALED_SOURCE_OK", "reference_map_id": MID,
            "size": SIZE, "connected_dry_cells": len(dry), "dry_landmarks": len(MARKS),
            "stadium_steps_each_direction": there[end], "stadium_forecourts": 1,
            "shared_opal_bede_facade_only": True, "stair_width": len(STAIRS),
            "optional_inert_light_footprints": len(GLOW), "lighting_or_battle_proven": False,
            "forest_pair": pair, "new_ids": 0, "events": 0, "transfers": 0, "native": False,
            "installed": False, "map_sha256": sha256(raw).hexdigest()}


def change(rows, pt, tile):
    x, y = pt
    before = rows[y]
    rows[y] = before[:x] + tile + before[x+1:]


class Contract(unittest.TestCase):
    def setUp(self):
        self.city, self.glim, self.proof = layout(), forest.layout(), read("galar_route05_source_roles.json")

    def test_deterministic_single_facade_and_two_sealed_directions(self):
        result = compile_city(self.city, self.proof, self.glim)
        self.assertEqual(result, compile_city(layout(), self.proof, forest.layout()))
        self.assertEqual((result["stadium_forecourts"], result["stair_width"], result["optional_inert_light_footprints"]),
                         (1, 3, 4))
        self.assertEqual(result["forest_pair"]["local_facing"], ["east", "west"])
        self.assertFalse(result["forest_pair"]["enabled"] or result["forest_pair"]["world_alignment_verified"])
        self.assertEqual((result["events"], result["transfers"], result["new_ids"]), (0, 0, 0))

    def test_reject_opening_either_side_before_story(self):
        change(self.city, CAPS["forest_landing"], "P")
        with self.assertRaisesRegex(ValueError, "stay sealed"):
            compile_city(self.city, self.proof, self.glim)
        change(self.glim, forest.CAPS["ballonlea"], "P")
        with self.assertRaisesRegex(ValueError, "stay sealed"):
            compile_city(layout(), self.proof, self.glim)

    def test_reject_different_but_walkable_forest_hash(self):
        x, y = forest.LANDMARKS["lower_fork"]
        original = self.glim[y][x]
        change(self.glim, (x, y), "P" if original != "P" else ",")
        with self.assertRaisesRegex(ValueError, "exact closed Glimwood source"):
            compile_city(self.city, self.proof, self.glim)

    def test_reject_light_or_stadium_prop_replacement(self):
        for pt in (CAPS["stadium_approach"], GLOW["meadow"]):
            with self.subTest(point=pt), self.assertRaisesRegex(ValueError, "remain inert"):
                self.city = layout()
                change(self.city, pt, "P")
                compile_city(self.city, self.proof, self.glim)

    def test_no_backstairs_or_extra_dry_seam(self):
        change(self.city, (42, 17), "P")
        with self.assertRaisesRegex(ValueError, "unreviewed shortcut"):
            compile_city(self.city, self.proof, self.glim)

    def test_refuse_palette_or_early_reservation_change(self):
        proof = deepcopy(self.proof)
        proof["roles"]["809"] = [0, 0, 0]
        with self.assertRaisesRegex(ValueError, "tile role"):
            compile_city(self.city, proof, self.glim)
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        forest.reservations(reg, cat)
        reg["maps"]["galar:swsh:ballonlea"]["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "reference-only"):
            forest.reservations(reg, cat)


if __name__ == "__main__":
    forest.reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_city(layout(), read("galar_route05_source_roles.json"), forest.layout()),
                     sort_keys=True))
    unittest.main(verbosity=2)
