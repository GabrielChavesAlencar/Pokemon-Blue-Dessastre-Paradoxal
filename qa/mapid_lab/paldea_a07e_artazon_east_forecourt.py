"""A07e: original pedestrian forecourt inside Artazon; no claim of a paired seam."""
from collections import deque
import json
import unittest

import paldea_a07d_schedar_approach as schedar
import paldea_artazon as art

cabo = art.cabo
W, H = art.W, art.H
CENTER = art.MARKS["east_center_front"]
COURT = (56, 21)
STREET = frozenset((x, y) for x in range(53, 58) for y in range(20, 24))
PLANTERS = frozenset({(55, 24), (57, 24), (56, 25)})
BOUNDARY = frozenset((x, y) for y in range(H) for x in range(W)
                     if x in (0, W - 1) or y in (0, H - 1))
WEST_CAP = art.ENDS["south_province_three_west"][1]


def idx(point):
    x, y = point
    return x + W * y


def geometry():
    grid = art.geometry()
    for x, y in STREET | PLANTERS:
        n = idx((x, y))
        cabo.need(x <= W - 3 and grid[1][n] == grid[2][n] == 0
                  and grid[0][n] in range(385,390),
                  "forecourt overlaps a protected location")
        if (x, y) in STREET:
            grid[0][n] = art.STREET[(x + 2 * y) % len(art.STREET)]
        else:
            grid[1][n] = art.STONE
    return grid


def proof(grid, receipt):
    previous = art.geometry()
    cabo.need(len(grid) == 3 and all(len(plane) == W * H for plane in grid),
              "incorrect Artazon grid")
    for layer, allowed in enumerate((STREET, PLANTERS, frozenset())):
        changed = {(n % W, n // W) for n, (before, after) in
                   enumerate(zip(previous[layer], grid[layer])) if before != after}
        cabo.need(changed == allowed, "unauthorized tile edit")
    cabo.need(all(grid[0][idx((x,y))] == art.STREET[(x + 2 * y) % len(art.STREET)]
                  for x,y in STREET)
              and all(grid[1][idx(pt)] == art.STONE for pt in PLANTERS),
              "edited tile differs from the reviewed plan")
    flags = {int(k): v for k, v in receipt["passage"].items()}
    pri = {int(k): v for k, v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"] == 1 and receipt["table_sha256"] == cabo.TABLE_HASHES
              and all(tile == 0 or tile in flags and tile in pri for p in grid for tile in p),
              "unverified palette")
    cabo.need(all(grid[layer][idx(pt)] == previous[layer][idx(pt)]
                  for layer in range(3) for pt in BOUNDARY)
              and grid[1][idx(WEST_CAP)] == art.CAP and not (BOUNDARY & (STREET | PLANTERS)),
              "an exterior cap or perimeter was changed")
    total = art.audit(grid, flags, pri)

    # Both directions must fit entirely inside the same Artazon preview;
    # no side of an Area One connection is chosen or claimed here.
    def allows(pt, mask):
        x, y = pt
        return (0 <= x < W and 0 <= y < H
                and not any(layer[idx(pt)] and flags[layer[idx(pt)]] & mask for layer in grid))

    def distance(first, last):
        queue, seen = deque([(first, 0)]), {first}
        while queue:
            p, steps = queue.popleft()
            if p == last:
                return steps
            for dx,dy,outward,inward in cabo.DIR:
                q = p[0] + dx, p[1] + dy
                if q not in seen and allows(p,outward) and allows(q,inward):
                    seen.add(q)
                    queue.append((q,steps + 1))
        return None

    steps = distance(CENTER, COURT)
    cabo.need(steps == 5 and distance(COURT, CENTER) == steps
              and all(distance(CENTER, pt) is not None for pt in STREET)
              and all(not any(allows(pt, mask) for mask in (1,2,4,8)) for pt in BOUNDARY),
              "lost reversible city route or opened a path through the perimeter")
    raw = cabo.pack({"width": W, "height": H}, 1, grid)
    model = cabo.loads(raw).attrs
    cabo.need((model["@width"], model["@height"], model["@tileset_id"]) == (W,H,1)
              and not (model["@events"] or model["@encounter_list"]
                       or model["@autoplay_bgm"] or model["@autoplay_bgs"])
              and cabo.table(model["@data"], 3, W, H, 3) == tuple(tile for plane in grid for tile in plane),
              "in-memory Artazon round trip diverged or added behavior")
    return {"map_reference": art.ID, "paved_tiles": len(STREET), "planters": len(PLANTERS),
            "center_steps_each_way": steps, "dry_cells": total,
            "boundary_tiles_unchanged": len(BOUNDARY), "sha256": cabo.sha(raw),
            "area_one_connection": False, "files_written": 0, "allocations": 0,
            "events": 0, "transfers": 0, "native_gameplay_tested": False}


def verify_references(receipt):
    reg = cabo.json_read(cabo.HERE / "extended_registry.json")
    catalog = cabo.json_read(cabo.HERE / "paldea_lab_candidate.json")
    art.own(reg, catalog)
    ref = cabo.json_read(cabo.HERE / "paldea_a07b_east_one_reference.json")
    row = ref["routes"]["artazon-east-center_to_area-one-center"]
    cabo.need(ref["ids"]["artazon"] == art.ID and ref["ids"]["area_one"] == 8021
              and row["status"] == "reference_only" and row["endpoints"] is None,
              "an Artazon–Area One seam must be reviewed independently")
    a07d = schedar.proof(schedar.geometry(), receipt)
    cabo.need(a07d["id"] == 8021 and a07d["transfers"] == 0 and not a07d["mission_implemented"],
              "independent Schedar approach lost its closed state")


class Cases(unittest.TestCase):
    def setUp(self):
        self.receipt = cabo.json_read(cabo.HERE / "paldea_artazon_palette_receipt.json")
        self.grid = geometry()

    def test_forecourt_dry_and_separate(self):
        verify_references(self.receipt)
        result = proof(self.grid, self.receipt)
        self.assertEqual((result["paved_tiles"], result["planters"], result["center_steps_each_way"]),
                         (20,3,5))
        self.assertFalse(result["area_one_connection"])

    def test_reject_east_seam(self):
        self.grid[1][idx((W-1,21))] = 0
        with self.assertRaisesRegex(ValueError, "unauthorized tile edit"):
            proof(self.grid, self.receipt)

    def test_reject_removing_west_cap(self):
        self.grid[1][idx(WEST_CAP)] = 0
        with self.assertRaisesRegex(ValueError, "unauthorized tile edit"):
            proof(self.grid, self.receipt)

    def test_reject_missing_planter(self):
        self.grid[1][idx((55,24))] = 0
        with self.assertRaisesRegex(ValueError, "unauthorized tile edit"):
            proof(self.grid, self.receipt)

    def test_reject_unverified_street_tile(self):
        self.grid[0][idx((53,20))] = 0
        with self.assertRaisesRegex(ValueError, "reviewed plan"):
            proof(self.grid, self.receipt)

    def test_reject_center_footprint_change(self):
        self.grid[2][idx((50,15))] = 0
        with self.assertRaisesRegex(ValueError, "unauthorized tile edit"):
            proof(self.grid, self.receipt)


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cases))
    raise_on_failure = not result.wasSuccessful() or result.testsRun != 6
    if raise_on_failure:
        raise SystemExit(1)
    receipt = cabo.json_read(cabo.HERE / "paldea_artazon_palette_receipt.json")
    print("MAPID_PALDEA_A07E_ARTAZON_EAST_FORECOURT_OK " + json.dumps(proof(geometry(),receipt), sort_keys=True))
