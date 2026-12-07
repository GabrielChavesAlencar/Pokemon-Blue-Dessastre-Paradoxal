"""Read-only B04e: match four authored dry approaches without making a crossing.

Coordinates come from the generated B04b/c/d QA maps, not donor geography.
East-to-east cannot be a direct border seam. A portal or redesigned approach
would be a separate decision; this script does not instantiate either.
"""
from collections import deque
import json
import unittest

import galar_b04b_hulbury_sealed as port
import galar_b04c_mine2_dry as mine
import galar_b04d_outskirts_sealed as road
from galar_postwick_pilot import check
from galar_route05 import read

HULBURY, MINE, OUTSKIRTS = port.MID, mine.MID, road.MID
SIZE = {HULBURY: port.SIZE, MINE: mine.SIZE, OUTSKIRTS: road.SIZE}
PIN = {
    HULBURY: ("2125e824655e73c8783cf2ef1f9569f888bf3ab6cab486c8d298ecf0e8faf058", 1013),
    MINE: ("48e403b7e4fdafe07c1bac5799d863fcdd7507923792f67460abf7d9b0a9c823", 820),
    OUTSKIRTS: ("d6bc5f755f687f8fc85b39e012c2e916f46ea24729f2d6ff63df0766316ee92e", 636),
}
DIRS = {(1, 0): "east", (-1, 0): "west", (0, -1): "north", (0, 1): "south"}
PORTS = {
    "hulbury_mine": (HULBURY, port.MARKS["mine_2"], port.CAPS["mine_2"]),
    "mine_hulbury": (MINE, mine.MARKS["hulbury"], mine.MOUTHS[0]),
    "mine_outskirts": (MINE, mine.MARKS["outskirts"], mine.MOUTHS[1]),
    "outskirts_mine": (OUTSKIRTS, road.MARKS["mine_2"], road.CAPS["mine_2"]),
}
# Explicit longitudinal interior routes only. These are not world coordinates.
LOCAL_PATHS = {
    HULBURY: (port.MARKS["route_05"], PORTS["hulbury_mine"][1]),
    MINE: (PORTS["mine_hulbury"][1], PORTS["mine_outskirts"][1]),
    OUTSKIRTS: (PORTS["outskirts_mine"][1], road.MARKS["motostoke"]),
}
KNOWN_ENDS = {
    "hulbury_mine": ((62, 22), (63, 22)),
    "mine_hulbury": ((1, 11), (0, 11)),
    "mine_outskirts": ((56, 29), (57, 29)),
    "outskirts_mine": ((60, 10), (61, 10)),
}
PAIRS = (("hulbury_mine", "mine_hulbury"), ("mine_outskirts", "outskirts_mine"))
PASSABLE = {
    HULBURY: {k for k in port.ROLE_TILES if k not in port.BLOCKED},
    MINE: {k for k, mask in mine.FLAGS.items() if mask == 0},
    OUTSKIRTS: {k for k, (_, mask, _) in road.ROLE.items() if mask == 0},
}


def model_inputs():
    return {HULBURY: port.layout(), MINE: mine.layout(), OUTSKIRTS: road.layout()}


def distances(start, cells):
    check(start in cells, "dry path start missing")
    seen = {start: 0}
    todo = deque([start])
    while todo:
        x, y = here = todo.popleft()
        for dx, dy in DIRS:
            point = (x + dx, y + dy)
            if point in cells and point not in seen:
                seen[point] = seen[here] + 1
                todo.append(point)
    return seen


def endpoint(mid, standing, cap, dry):
    w, h = SIZE[mid]
    x, y = cap
    dx, dy = x - standing[0], y - standing[1]
    check((dx, dy) in DIRS and standing in dry and cap not in dry and
          ((dx, dy) == (1, 0) and x == w - 1 or
           (dx, dy) == (-1, 0) and x == 0 or
           (dx, dy) == (0, 1) and y == h - 1 or
           (dx, dy) == (0, -1) and y == 0),
          "expected a dry landing facing a closed outer cap")
    return {"reference_map_id": mid, "standing": standing, "closed_cap": cap,
            "vector": (dx, dy), "facing_cap": DIRS[(dx, dy)]}


def pair_projection(left, right):
    check(left["reference_map_id"] != right["reference_map_id"], "cannot pair a map with itself")
    a, b = left["vector"], right["vector"]
    opposite = a == (-b[0], -b[1])
    return {
        "map_ids": (left["reference_map_id"], right["reference_map_id"]),
        "facing_caps": (left["facing_cap"], right["facing_cap"]),
        "directional_result": "opposite_caps_only" if opposite else "same_face_no_direct_seam",
        "world_coordinates_proven": False, "enabled": False,
    }


def verify(rows, outdoor, cave):
    road.reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    check(set(rows) == set(PIN), "three exact scoped map reservations required")
    reports = {
        HULBURY: port.compile_geometry(rows[HULBURY], outdoor),
        MINE: mine.compile_model(rows[MINE], cave),
        OUTSKIRTS: road.compile_geometry(rows[OUTSKIRTS], outdoor),
    }
    all_dry = {}
    paths = {}
    for mid, (sha, count) in PIN.items():
        result = reports[mid]
        check(result["reference_map_id"] == mid and (result["map_sha256"], result["dry"]) == (sha, count)
              and all(result[key] == 0 for key in ("events", "transfers", "new_ids"))
              and not result["integrated"] and not result["native"], "source proof changed or was activated")
        all_dry[mid] = {(x, y) for y, line in enumerate(rows[mid]) for x, symbol in enumerate(line)
                        if symbol in PASSABLE[mid]}
        start, finish = LOCAL_PATHS[mid]
        forward, reverse = distances(start, all_dry[mid]), distances(finish, all_dry[mid])
        check(len(forward) == len(reverse) == count and forward[finish] == reverse[start],
              "dry internal routes must stay passable in both directions")
        paths[mid] = forward[finish]

    check({name: (standing, cap) for name, (_, standing, cap) in PORTS.items()} == KNOWN_ENDS,
          "the authored endpoints were changed without a new proof")
    ends = {name: endpoint(mid, stand, cap, all_dry[mid]) for name, (mid, stand, cap) in PORTS.items()}
    pairs = [pair_projection(ends[a], ends[b]) for a, b in PAIRS]
    check([r["directional_result"] for r in pairs] == ["opposite_caps_only", "same_face_no_direct_seam"],
          "review caps before treating a pairing as geometrically aligned")
    return {
        "marker": "MAPID_GALAR_B04E_SEALED_ENDPOINTS_OK", "closed_endpoints": ends,
        "pairing_study_only": pairs, "dry_steps_each_direction": paths,
        "three_disconnected_maps": True, "connected_dry_cells_total": sum(n for _, n in PIN.values()),
        "events": 0, "transfers": 0, "new_ids": 0, "native": False, "installed": False,
    }


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.outdoor, self.cave = (model_inputs(), read("galar_route05_source_roles.json"),
                                              read("galar_mine01_source_roles.json"))

    def test_real_models_and_unambiguously_closed_pairing(self):
        result = verify(self.rows, self.outdoor, self.cave)
        self.assertEqual(result["connected_dry_cells_total"], 2469)
        first, second = result["pairing_study_only"]
        self.assertEqual(first["facing_caps"], ("east", "west"))
        self.assertEqual(second["facing_caps"], ("east", "east"))
        self.assertTrue(all(not row["enabled"] and not row["world_coordinates_proven"] for row in (first, second)))
        self.assertTrue(all(steps > 0 for steps in result["dry_steps_each_direction"].values()))

    def test_every_endpoint_keeps_its_outer_cap_blocked(self):
        for name, (mid, _, (x, y)) in PORTS.items():
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "sealed"):
                changed = model_inputs()
                old = changed[mid][y]
                changed[mid][y] = old[:x] + "P" + old[x+1:]
                verify(changed, self.outdoor, self.cave)

    def test_reject_off_by_one_entry_or_moved_cap(self):
        with self.assertRaisesRegex(ValueError, "closed outer cap"):
            endpoint(OUTSKIRTS, (59, 10), (61, 10), {(59, 10)})
        with self.assertRaisesRegex(ValueError, "closed outer cap"):
            endpoint(OUTSKIRTS, (60, 10), (60, 11), {(60, 10)})

    def test_cannot_pair_two_mouths_on_the_same_map(self):
        with self.assertRaisesRegex(ValueError, "itself"):
            pair_projection({"reference_map_id": MINE}, {"reference_map_id": MINE})

    def test_reject_dry_but_unpinned_retile(self):
        # Ordinary dry-to-dry edit: local path survives, but the source SHA does not.
        old = self.rows[HULBURY][12]
        self.assertEqual(old[1], ".")
        self.rows[HULBURY][12] = old[:1] + "P" + old[2:]
        with self.assertRaisesRegex(ValueError, "source proof changed"):
            verify(self.rows, self.outdoor, self.cave)


if __name__ == "__main__":
    print(json.dumps(verify(model_inputs(), read("galar_route05_source_roles.json"),
                            read("galar_mine01_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
