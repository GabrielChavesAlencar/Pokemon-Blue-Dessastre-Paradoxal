"""AL01z: align two source studies without creating a map, portal or transfer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unittest

import alola_big_wave_beach as beach
import alola_sandy_cave_sealed_study as cave
from alola_iki_stage import need
from alola_trainers_school import reach, rectangle

BEACH_ANCHOR = (12, 30)
CAVE_ANCHOR = (15, 2)
CAVE_OFFSET = (-3, 35)


def translate(points, offset):
    dx, dy = offset
    return {(x + dx, y + dy) for x, y in points}


def fit(p, blocking, cave_grid, offset=CAVE_OFFSET):
    bw, bh = p["size"]
    cw, ch = cave.SIZE
    need((bw, bh, cw, ch) == (41, 34, 32, 22), "untested authored dimensions")
    need(p["reference_id"] == 6035 and p["ports"] == beach.CAPS and
         type(p["effects"]) is int and p["effects"] == 0, "beach remains reference only")
    need(tuple(p["anchors"]["sandy_cave_approach"]) == BEACH_ANCHOR and
         cave.SHELVES["beach_entry_shelf"][1] == CAVE_ANCHOR, "wrong approach landmark")
    need(type(offset) is tuple and len(offset) == 2 and all(type(n) is int for n in offset)
         and offset == CAVE_OFFSET, "unaligned or touching source studies")

    beach_box = rectangle((0, 0, bw-1, bh-1))
    cave_box = rectangle((0, 0, cw-1, ch-1))
    need(blocking <= beach_box and set(cave_grid) == cave_box, "cells outside source studies")
    cave_dry, water = cave.validate_plan(cave_grid)
    beach_dry = beach_box - blocking
    beach_cap = rectangle(p["cave_cap"])
    need(beach_cap == rectangle((11,31,13,32)), "wrong closed frontage")
    # North rim of the cave and the three beach-frontage lanes share x=11..13,
    # but the lanes, beach rim, unallocated gap and cave rim are never traversable.
    need(cave.ROCK_CAPS["beach"] == CAVE_ANCHOR[:1] + (0,), "wrong cave face")
    cave_cap = {(x, 0) for x in range(CAVE_ANCHOR[0]-1, CAVE_ANCHOR[0]+2)}
    cap_global = translate(cave_cap, offset)
    need({x for x, _ in cap_global} == {x for x, _ in beach_cap} and
         (BEACH_ANCHOR[0], CAVE_ANCHOR[1]+offset[1]) in translate({CAVE_ANCHOR}, offset),
         "closed approaches must share the centerline")
    beach_rim = {(x,y) for x,y in beach_box if x in (0,bw-1) or y in (0,bh-1)}
    need(beach_rim | beach_cap <= blocking and all(cave_grid[pt] == "#" for pt in cave_cap),
         "an aligned lane or external boundary is open")

    cave_global = translate(cave_box, offset)
    need(beach_box.isdisjoint(cave_global) and
         set(range(bh, offset[1])) == {34}, "missing unallocated spacer")
    translated_dry = translate(cave_dry, offset)
    dry = beach_dry | translated_dry
    beach_area = reach(BEACH_ANCHOR, dry)
    cave_approach = next(iter(translate({CAVE_ANCHOR}, offset)))
    cave_shelf = translate(rectangle(cave.SHELVES["beach_entry_shelf"][0]), offset)
    cave_area = reach(cave_approach, dry)
    need(beach_area == beach_dry and cave_area == cave_shelf and
         beach_area.isdisjoint(cave_area) and dry.isdisjoint(translate(water, offset)),
         "a dry seam or water bypass was introduced")

    lane_rows = range(BEACH_ANCHOR[1]+1, offset[1]+1)
    lanes = {(x,y) for x in (11,12,13) for y in lane_rows}
    need(lanes.isdisjoint(dry), "alignment created traversable lane")
    fingerprint = json.dumps({"beach": sorted(beach_dry), "cave": sorted(translated_dry),
                              "blocked_lane": sorted(lanes)}, separators=(",", ":")).encode("ascii")
    return {"beach_ref_id": 6035, "cave_map_id": None, "axis_x": BEACH_ANCHOR[0],
            "cave_offset": offset, "approach_width": 3,
            "blocked_or_unallocated_lane_cells": len(lanes),
            "unallocated_gap_rows": 1, "beach_dry_cells": len(beach_area),
            "cave_entry_shelf_cells": len(cave_area), "pair_shape_sha256": sha256(fingerprint).hexdigest(),
            "walkable_paths_between": 0, "transfers": 0, "events": 0, "files_written": 0,
            "installed": False, "native": False}


def inspect(p, layers, blocking, grid, original=None):
    cave.verify_unallocated()
    report = fit(p, blocking, grid)
    beach.check(p, layers, blocking)
    if original is not None:
        outside = beach.source_proof(original, p, layers, blocking)
        inside = cave.audit(original)
        report.update(kanto_outside_slot=outside["actual_slot"], kanto_caves_slot=inside["kanto_slot"],
                      exact_palette_cells=outside["cells_audited"]+inside["verified_cells"])
    return report


class SealedPair(unittest.TestCase):
    def setUp(self):
        self.p = beach.load_plan()
        self.layers, self.blocked, _ = beach.geometry(self.p)
        self.grid = cave.plan()

    def test_alignment_is_inert_and_repeatable(self):
        r = inspect(self.p, self.layers, self.blocked, self.grid)
        self.assertEqual(r, fit(self.p, self.blocked, self.grid))
        self.assertEqual((r["axis_x"], r["approach_width"], r["blocked_or_unallocated_lane_cells"]), (12,3,15))
        self.assertEqual((r["cave_entry_shelf_cells"], r["walkable_paths_between"]), (30,0))
        self.assertIsNone(r["cave_map_id"])
        self.assertFalse(r["installed"] or r["native"])

    def test_deny_open_beach_lanes_or_side_rim(self):
        for point in ((12,31),(11,32),(13,33),(0,21)):
            with self.subTest(point=point), self.assertRaisesRegex(ValueError, "boundary"):
                fit(self.p, self.blocked-{point}, self.grid)

    def test_deny_open_cave_lanes_or_water_cut(self):
        for point in ((14,0),(15,0),(16,0)):
            with self.subTest(point=point), self.assertRaisesRegex(ValueError, "capped"):
                fit(self.p, self.blocked, self.grid | {point:"."})
        joined = self.grid | {(15,y):"." for y in range(6,9)}
        with self.assertRaisesRegex(ValueError, "joined"):
            fit(self.p, self.blocked, joined)

    def test_deny_offsets(self):
        for off in ((-2,35),(-3,34),(-3,33),(-3,36),(-3.,35),(-3,True)):
            with self.subTest(off=off), self.assertRaisesRegex(ValueError, "unaligned"):
                fit(self.p, self.blocked, self.grid, off)

    def test_deny_changed_owner_and_port(self):
        for patch in ({"reference_id":6036}, {"ports":beach.CAPS | {"sandy_cave":True}}, {"effects":1}):
            with self.subTest(patch=patch), self.assertRaisesRegex(ValueError, "reference"):
                fit(self.p | patch, self.blocked, self.grid)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--frlg", type=Path)
    args = ap.parse_args()
    if args.self_test:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SealedPair))
        if not result.wasSuccessful() or result.testsRun != 5:
            raise SystemExit(1)
    p = beach.load_plan()
    layers, blocked, _ = beach.geometry(p)
    report = inspect(p, layers, blocked, cave.plan(), args.frlg.resolve(strict=True) if args.frlg else None)
    print("MAPID_ALOLA_AL01Z_CLOSED_PAIR_OK " + json.dumps(report, sort_keys=True))
