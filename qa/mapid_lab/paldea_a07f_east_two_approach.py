"""A07f: authored dry study of Levincia's southern approach; never a live map."""
from collections import deque
import json
import unittest

import paldea_artazon as art

cabo = art.cabo
ID, KEY, W, H = 8022, "paldea:sv:province_11", 52, 36
PALETTE = cabo.HERE / "paldea_artazon_palette_receipt.json"
STONE, CAP = art.STONE, art.CAP
COAST_START = 43
CAPS = {
    "area_one_south_unpaired": frozenset((x, H - 1) for x in (16, 17, 18)),
    "levincia_south_bridge_unpaired": frozenset((x, 0) for x in (37, 38, 39)),
    "sea_cliff_lookout": frozenset((COAST_START, y) for y in (14, 15, 16)),
}
MARKS = {
    "south_inland_apron": (17, 34), "inland_fork": (17, 20),
    "north_bridge_forecourt": (38, 1), "cliff_overlook": (41, 15),
    "lighthouse_footing": (39, 26),
}
RIDGE_OPENING = frozenset((29, y) for y in (19, 20, 21))
RIDGE = {(29, y) for y in range(1, H - 1)} - RIDGE_OPENING
HILLS = ((7, 15, 6, 8), (8, 10, 12, 17), (32, 34, 8, 12), (30, 34, 28, 28))
ROADS = ((16, 18, 26, 34), (16, 28, 19, 21), (16, 18, 19, 26),
         (28, 39, 19, 21), (37, 39, 1, 19), (39, 41, 15, 17),
         (37, 39, 20, 26), (38, 40, 25, 26))
TREES = ((4, 12), (19, 29), (23, 7), (30, 24), (40, 31))
LIGHTHOUSE = ((1961, 1962, 1963), (1969, 1970, 1971),
              (1977, 1978, 1979), (1994, 1995, 1996))


def index(point):
    return point[0] + W * point[1]


def rect(bounds):
    x0, x1, y0, y1 = bounds
    return {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


def geometry():
    ground = [385 + (x + 3 * y + x * y) % 5 for y in range(H) for x in range(W)]
    walls = [0] * (W * H)
    props = [0] * (W * H)
    for x, y in ((x, y) for y in range(H) for x in range(W)):
        if x in (0, W - 1) or y in (0, H - 1) or x >= COAST_START or (x, y) in RIDGE:
            walls[index((x, y))] = STONE
    for hill in HILLS:
        for point in rect(hill):
            walls[index(point)] = STONE
    for road in ROADS:
        for point in rect(road):
            x, y = point
            n = index(point)
            cabo.need(walls[n] == 0, "road intersects blocked terrain")
            near_city = 37 <= x <= 39 and 1 <= y <= 8
            palette = art.STREET if near_city else art.DIRT
            ground[n] = palette[(x + 3 * y) % len(palette)]
    for points in CAPS.values():
        for point in points:
            n = index(point)
            cabo.need(walls[n] == STONE, "cap did not start closed")
            walls[n] = CAP
    for (x0, y0), stamp in [((38, 27), LIGHTHOUSE), *((p, art.STAMPS["tree"]) for p in TREES)]:
        for y, row in enumerate(stamp, y0):
            for x, tile in enumerate(row, x0):
                if not tile:
                    continue
                n = index((x, y))
                cabo.need(not walls[n] and not props[n] and ground[n] in range(385, 390),
                          "prop overlaps a path or hard boundary")
                walls[n], props[n] = STONE, tile
    return [ground, walls, props]


def verify(planes, receipt):
    cabo.need(len(planes) == 3 and all(len(layer) == W * H for layer in planes), "malformed map")
    cabo.need(receipt["table_sha256"] == cabo.TABLE_HASHES and receipt["palette_id"] == 1,
              "wrong pinned Kanto Outside palette")
    passage = {int(k): v for k, v in receipt["passage"].items()}
    priority = {int(k): v for k, v in receipt["priority"].items()}
    cabo.need(all(v == 0 or v in passage and v in priority for layer in planes for v in layer),
              "unverified tile")
    ground, walls, props = planes
    cabo.need(all(ground), "empty ground")

    def walkable(point, mask=15):
        x, y = point
        return (0 <= x < W and 0 <= y < H
                and not any(v and passage[v] & mask for v in (layer[index(point)] for layer in planes)))

    def walk(seed, exclude=frozenset()):
        cabo.need(walkable(seed) and seed not in exclude, "blocked starting point")
        visited = {seed: 0}
        queue = deque([seed])
        while queue:
            x, y = p = queue.popleft()
            for dx, dy, leaving, entering in cabo.DIR:
                dest = (x + dx, y + dy)
                if dest not in visited and dest not in exclude and walkable(p, leaving) and walkable(dest, entering):
                    visited[dest] = visited[p] + 1
                    queue.append(dest)
        return visited

    for x, y in ((x, y) for y in range(H) for x in range(W)):
        point = (x, y)
        if x in (0, W - 1) or y in (0, H - 1) or x >= COAST_START:
            cabo.need(not any(walkable(point, bit) for bit in (1, 2, 4, 8)), "opened edge or coast")
        if props[index(point)]:
            cabo.need(walls[index(point)] == STONE and not walkable(point), "walkable prop footprint")
    for label, points in CAPS.items():
        cabo.need(all(walls[index(p)] == CAP for p in points), "changed cap: " + label)
    origin = MARKS["south_inland_apron"]
    reached = walk(origin)
    dry = {p for p in rect((1, W - 2, 1, H - 2)) if walkable(p)}
    cabo.need(set(reached) == dry, "island of disconnected dry cells")
    for label, point in MARKS.items():
        cabo.need(point in reached and origin in walk(point), "unreachable landmark " + label)
    cabo.need(all(walkable(point) for point in RIDGE_OPENING), "blocked ridge lanes")
    cabo.need(MARKS["north_bridge_forecourt"] not in walk(origin, RIDGE_OPENING), "dry bypass around ridge")
    return len(reached), reached[MARKS["north_bridge_forecourt"]]


def source_guard(registry, candidates, ref):
    owner = cabo.validate(registry)
    case = {"key": KEY, "name": "East Province (Area Two)", "source_code": "P11",
            "id": ID, "state": "reference_only"}
    reservation = registry["maps"][KEY]
    cabo.need(owner.get(ID) == KEY and reservation.get("owner") == "paldea"
              and reservation.get("state") == "reserved" and reservation.get("evidence") == cabo.PLAN
              and candidates["owner"] == "paldea"
              and [m for m in candidates["maps"] if m["id"] == ID or m["key"] == KEY] == [case],
              "P11 reservation is no longer reference only")
    cabo.need(ref["ids"]["area_two"] == ID and ref["ids"]["area_one"] == 8021
              and ref["ids"]["levincia"] == 8005
              and all(value["endpoints"] is None for value in ref["routes"].values()),
              "previous route evidence or reservation changed")


def proof():
    receipt = cabo.json_read(PALETTE)
    source_guard(cabo.json_read(cabo.HERE / "extended_registry.json"),
                 cabo.json_read(cabo.HERE / "paldea_lab_candidate.json"),
                 cabo.json_read(cabo.HERE / "paldea_a07b_east_one_reference.json"))
    planes = geometry()
    dry, steps = verify(planes, receipt)
    blob = cabo.pack({"width": W, "height": H}, receipt["palette_id"], planes)
    restored = cabo.loads(blob).attrs
    cabo.need((restored["@width"], restored["@height"], restored["@tileset_id"]) == (W, H, 1)
              and not any(restored[k] for k in ("@events", "@encounter_list", "@autoplay_bgm", "@autoplay_bgs")),
              "unexpected map data or behavior")
    cabo.need(cabo.table(restored["@data"], 3, W, H, 3) == tuple(v for p in planes for v in p),
              "terrain did not round-trip")
    return {"reference_only_map": ID, "size": [W, H], "static_dry_cells": dry,
            "landmarks": len(MARKS), "dry_steps_to_sealed_bridge_forecourt": steps,
            "capped_directions": len(CAPS), "ridge_choke_width": len(RIDGE_OPENING),
            "sha256": cabo.sha(blob), "map_allocations": 0, "transfers": 0, "events": 0,
            "files_written": 0, "installed": False, "native_gameplay_tested": False}


class A07f(unittest.TestCase):
    def setUp(self):
        self.receipt = cabo.json_read(PALETTE)
        self.planes = geometry()

    def test_deterministic_dry_map(self):
        first = proof()
        self.assertEqual(first, proof())
        self.assertGreater(first["static_dry_cells"], 1000)
        self.assertEqual(first["capped_directions"], 3)
        self.assertFalse(first["installed"])

    def test_levincia_bridge_not_opened(self):
        self.planes[1][index((38, 0))] = 0
        with self.assertRaisesRegex(ValueError, "opened edge or coast"):
            verify(self.planes, self.receipt)

    def test_no_open_coastal_tile(self):
        self.planes[1][index((43, 28))] = 0
        with self.assertRaisesRegex(ValueError, "opened edge or coast"):
            verify(self.planes, self.receipt)

    def test_lighthouse_is_not_an_interior(self):
        self.planes[1][index((39, 27))] = 0
        with self.assertRaisesRegex(ValueError, "walkable prop footprint"):
            verify(self.planes, self.receipt)

    def test_ridge_can_not_be_bypassed(self):
        self.planes[1][index((29, 15))] = 0
        with self.assertRaisesRegex(ValueError, "dry bypass around ridge"):
            verify(self.planes, self.receipt)

    def test_unpaired_inputs_must_not_assert_coordinates(self):
        ref = cabo.json_read(cabo.HERE / "paldea_a07b_east_one_reference.json")
        ref["routes"]["area-two_to_levincia"]["endpoints"] = [[38, 0], [38, 35]]
        with self.assertRaisesRegex(ValueError, "previous route evidence"):
            source_guard(cabo.json_read(cabo.HERE / "extended_registry.json"),
                         cabo.json_read(cabo.HERE / "paldea_lab_candidate.json"), ref)

    def test_unreviewed_tile_rejected(self):
        self.planes[0][index(MARKS["north_bridge_forecourt"])] = 9000
        with self.assertRaisesRegex(ValueError, "unverified tile"):
            verify(self.planes, self.receipt)


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(A07f))
    if not result.wasSuccessful() or result.testsRun != 7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A07F_EAST_TWO_APPROACH_OK " + json.dumps(proof(), sort_keys=True))
