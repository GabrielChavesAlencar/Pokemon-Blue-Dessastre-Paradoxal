"""B06i Outer Spikemuth's west tunnel frontage, still closed.

Visual reference only: https://archives.bulbagarden.net/wiki/File:Galar_Route_9_Map.png
and the Route 9 Tunnel game recording https://www.youtube.com/watch?v=KGQmfOhj1dc.
The local descriptions document tunnel west of Outer Spikemuth, versus Marnie
east, then west through the tunnel towards Route 7:
https://bulbapedia.bulbagarden.net/wiki/Galar_Route_9#Outer_Spikemuth
https://www.thonky.com/pokemon-sword-shield/galar-route-9
No game screenshots, trace, imported art, live border or gate activation.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b05e_ballonlea_stadium_shell as inside
import galar_b06c_outer_spikemuth_sealed as coast
import galar_b06h_route09_tunnel_dry as tunnel
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

SIZE = coast.SIZE
TUNNEL_SHA = "bf3c0ef3a589f9bc49932280bab70312a442f5378e18c376baf871bc36dc296a"
COAST_SHA = "f1bfc50b91861879b15707af177d22f3a040ec41413a5a0a98411ebe28724d96"
BRANCH = rectangle(1, 7, 46, 9)
CHANGED = BRANCH | rectangle(44, 1, 46, 7)
CAPS = {**coast.CAPS, "late_tunnel": (0, 8)}
MARKS = {k: v for k, v in coast.MARKS.items() if k != "north_trail"}
MARKS.update({"late_tunnel": (1, 8), "west_walk_turn": (45, 12)})
FOYER_ROWS = (7, 8, 9)


def layout():
    rows = [list(row) for row in coast.layout()]
    for x, y in rectangle(44, 1, 46, 7):
        rows[y][x] = "B"
    for x, y in BRANCH:
        rows[y][x] = "P"
    return ["".join(row) for row in rows]


def check_profile(coast_rows, tunnel_rows, coast_dry, indoor):
    outer_w = {(1, y) for y in FOYER_ROWS}
    tunnel_e = {(tunnel.SIZE[0]-2, y) for y in FOYER_ROWS}
    check(all(coast_rows[y][0] == "B" and tunnel_rows[y][-1] == "B" for y in FOYER_ROWS) and
          outer_w <= coast_dry and all(inside.ROLE[tunnel_rows[y][x]][1] == 0 for x, y in tunnel_e),
          "both opposed three-cell approaches must be dry behind a fully blocked border")
    check(CAPS["late_tunnel"] == (MARKS["late_tunnel"][0]-1, MARKS["late_tunnel"][1]) and
          tunnel.CAPS["outer_spikemuth"] == (tunnel.STANDS["outer_spikemuth"][0]+1,
                                           tunnel.STANDS["outer_spikemuth"][1]),
          "expected west-facing coast stance and east-facing tunnel stance")
    return {"coast_local_facing": "west", "tunnel_local_facing": "east", "dry_profile_widths": [3, 3],
            "closed_rows_each": list(FOYER_ROWS), "world_alignment_verified": False, "transfer_enabled": False}


def compile_coast(rows, proof, old_receipt, tunnel_rows, tunnel_receipt, indoor):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= coast.ROLES.keys() for row in rows),
          "invalid revised coastal grid")
    check(old_receipt["map_sha256"] == COAST_SHA and old_receipt["transfers"] == 0 and
          tunnel_receipt["map_sha256"] == TUNNEL_SHA and tunnel_receipt["sealed_mouths"] == 2 and
          tunnel_receipt["bayward_route09_unchanged"] and tunnel_receipt["transfers"] == 0 and
          not tunnel_receipt["story_gate_implemented"],
          "exact original coast and tunnel receipts must remain inactive")
    xy = {(x, y): tile for y, row in enumerate(rows) for x, tile in enumerate(row)}
    old = coast.layout()
    check(all(tile == "B" for (x, y), tile in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[p] == "B" for p in CAPS.values()), "all four thresholds and the abandoned north cap stay sealed")
    check(all(tile == old[y][x] for (x, y), tile in xy.items() if (x, y) not in CHANGED) and
          {p for p, role in xy.items() if role == "W"} == coast.WATER,
          "geometry outside the replaced tunnel corridor must not change")
    check(all(xy[p] == "P" for p in BRANCH) and
          all(xy[p] == "B" for p in rectangle(44, 1, 46, 6)),
          "remove the old north route and keep the new west branch exact")
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "wrong recorded Kanto Outside source")
    hotel_roles = inside.ROLE
    check(indoor["slots"]["floor"]["id"] == hotel_roles["."][0], "wrong inert tunnel tile source")
    flags = [0] * (max(t[0] for t in coast.ROLES.values()) + 1)
    for tile, mask, tag in coast.ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "recorded native Kanto role changed")
        flags[tile] = mask
    tiles = [coast.ROLES[tile][0] for tile in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    start = MARKS["bay"]
    there = walk(start, dry)
    check(set(there) == dry and set(MARKS.values()) <= dry, "detached coastal route")
    cuts = {"main_shutter": coast.MAIN_CUT, "marnie_approach": coast.SIDE_CUT,
            "late_tunnel": coast.TUNNEL_CUT}
    steps = {}
    for key, cut in cuts.items():
        alternate = walk(start, dry-cut)
        goal = MARKS[key]
        check(cut <= dry and goal not in alternate and all(
            MARKS[other] in alternate for other in cuts if other != key),
            "keep main shutter, Marnie's lane and tunnel independent")
        check(there[goal] == walk(goal, dry)[start], "coastal walking paths must remain reversible")
        steps[key] = there[goal]
    check(all(steps[k] == old_receipt["steps_from_bay_landing_each_direction"][k]
              for k in ("main_shutter", "marnie_approach")), "unrelated coast approaches must not change")
    pair = check_profile(rows, tunnel_rows, dry, indoor)
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"], a["@tileset_id"]) == (w, h, 1) and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "exact coast binary round trip failed")
    return {"marker": "MAPID_GALAR_B06I_OUTER_WEST_TUNNEL_PROFILE_SOURCE_OK", "size": SIZE,
            "reference_map_id": coast.MID, "dry": len(dry), "dead_water": len(coast.WATER),
            "dry_landmarks": len(MARKS), "closed_coast_caps": len(CAPS), "previous_north_arm_removed": True,
            "unchanged_marnie_and_shutter": True, "steps_from_bay_each_way": steps, "local_profile": pair,
            "native": False, "installed": False, "story_gate_implemented": False,
            "events": 0, "transfers": 0, "new_ids": 0, "map_sha256": sha256(raw).hexdigest()}


def inputs():
    roles = read("galar_route05_source_roles.json")
    indoor = inside.role_observation()
    north, old = tunnel.neighbor_receipts()
    tunnel_rows = tunnel.layout()
    t_report = tunnel.compile_corridor(tunnel_rows, indoor, north, old)
    return roles, old, tunnel_rows, t_report, indoor


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = inputs()

    def test_authentic_relative_profile_without_global_alignment(self):
        a = compile_coast(layout(), *self.inputs)
        self.assertEqual(a, compile_coast(layout(), *self.inputs))
        self.assertEqual(a["local_profile"]["dry_profile_widths"], [3, 3])
        self.assertTrue(a["unchanged_marnie_and_shutter"] and a["previous_north_arm_removed"])
        self.assertFalse(a["local_profile"]["transfer_enabled"] or a["local_profile"]["world_alignment_verified"])

    def test_any_coast_opening_or_abandoned_north_mouth_rejected(self):
        for p in (*CAPS.values(), coast.CAPS["late_tunnel"]):
            rows = layout()
            coast.change(rows, p, "P")
            with self.subTest(at=p), self.assertRaisesRegex(ValueError, "stay sealed"):
                compile_coast(rows, *self.inputs)

    def test_frontages_and_water_outside_tunnel_preserved(self):
        for p in (MARKS["main_shutter"], MARKS["marnie_approach"], (16, 35)):
            rows = layout()
            coast.change(rows, p, ".")
            with self.subTest(at=p), self.assertRaisesRegex(ValueError, "outside the replaced"):
                compile_coast(rows, *self.inputs)

    def test_refuse_restoring_north_arm(self):
        rows = layout()
        coast.change(rows, (45, 3), "P")
        with self.assertRaisesRegex(ValueError, "remove the old north"):
            compile_coast(rows, *self.inputs)

    def test_both_planes_need_a_dry_three_cell_frontage_and_blocked_edge(self):
        for p, tile in (((47, 7), "."), ((46, 7), "B")):
            proof, old, rows, t, indoor = deepcopy(self.inputs)
            coast.change(rows, p, tile)
            with self.subTest(at=p), self.assertRaisesRegex(ValueError, "opposed three-cell"):
                compile_coast(layout(), proof, old, rows, t, indoor)

    def test_refuse_a_placeholder_story_enablement(self):
        proof, old, rows, t, indoor = deepcopy(self.inputs)
        t["story_gate_implemented"] = True
        with self.assertRaisesRegex(ValueError, "remain inactive"):
            compile_coast(layout(), proof, old, rows, t, indoor)


if __name__ == "__main__":
    coast.reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_coast(layout(), *inputs()), sort_keys=True))
    unittest.main(verbosity=2)
