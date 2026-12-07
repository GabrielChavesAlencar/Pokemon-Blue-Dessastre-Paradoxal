"""AL01x: original sealed Melemele Sea shoreline study; no engine files written.

References are geographic only, not imported maps. The dry regions cannot
connect to each other, to the ocean, or to the blocked Ten Carat Hill mouth.
No Poké Ride authority, portal, gameplay or story progress is introduced.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_kalae_bay import SEA, SAND, source_proof
from alola_iki_stage import CLIFF_FACE, HERE, TREE, need, read
from alola_trainers_school import map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads

KEY = "alola:usum:melemele_sea"
MAP_ID = 6039
SIZE = (48, 30)
REGIONAL_REFERENCE = "https://archives.bulbagarden.net/wiki/File:Alola_Melemele_Sea_Map.png"
GEOGRAPHY_REFERENCE = "https://bulbapedia.bulbagarden.net/wiki/Melemele_Sea"
SECTORS = {
    "hauoli_beachfront": ((1, 9, 5, 16), (3, 12)),
    "west_isolated_beach": ((11, 4, 18, 9), (14, 6)),
    "route1_outskirts": ((23, 7, 27, 16), (24, 12)),
    "east_north_islet": ((33, 4, 39, 9), (35, 6)),
    "east_south_islet": ((39, 18, 45, 23), (42, 20)),
}
CAPS = {
    "hauoli_beachfront": (0, 12),
    "route1_outskirts": (23, 0),
    "ten_carat_hill": (17, 9),
    "western_ocean": (10, 29),
    "eastern_ocean": (35, 29),
    "south_islet_rocks": (42, 24),
}


def verify_owner(registry, candidate):
    need(validate(registry).get(MAP_ID) == KEY and
         registry["maps"][KEY]["owner"] == "alola" and
         registry["maps"][KEY]["state"] == "reserved", "central AD02 reservation differs")
    rows = [row for row in candidate["maps"] if row["id"] == MAP_ID or row["key"] == KEY]
    need(rows == [{"key": KEY, "name": "Melemele Sea", "area": "melemele",
                   "source_code": "AD02_AREAS", "id": MAP_ID, "state": "reference_only"}],
         "regional AD02 reference differs")


def terrain():
    w, h = SIZE
    outer = rectangle((0, 0, w - 1, h - 1)) - rectangle((1, 1, w - 2, h - 2))
    split = rectangle((20, 1, 22, 28))
    ring = rectangle((38, 17, 46, 24)) - rectangle(SECTORS["east_south_islet"][0])
    rocks = split | ring | {(17, 9), (18, 9)} | rectangle((9, 20, 11, 22)) | rectangle((31, 14, 33, 16))
    ground, decoration, high = [SEA] * (w * h), [0] * (w * h), [0] * (w * h)
    for box, _ in SECTORS.values():
        for x, y in rectangle(box) - rocks:
            ground[x + y * w] = SAND[(x + 2 * y) % len(SAND)]
    for x, y in outer | rocks:
        decoration[x + y * w] = TREE if (x, y) in outer else CLIFF_FACE
    layers = ground, decoration, high
    return layers, check(layers)


def check(layers):
    w, h = SIZE
    need(len(layers) == 3 and all(len(row) == w * h for row in layers), "incomplete tile table")
    ground, decoration, high = layers
    floor = {(x, y) for y in range(h) for x in range(w) if not decoration[x + y*w]
             and ground[x + y*w] in SAND}
    boundary = rectangle((0, 0, w - 1, h - 1)) - rectangle((1, 1, w - 2, h - 2))
    water = {(x, y) for y in range(h) for x in range(w)
             if not decoration[x+y*w] and ground[x+y*w] == SEA}
    known = set(SAND) | {SEA}
    need(not any(high) and set(ground) <= known and set(decoration) <= {0,TREE,CLIFF_FACE},
         "unverified tile or plane")
    need(not floor & boundary and all(decoration[x+y*w] == TREE for x,y in boundary),
         "external boundary opened")
    need(not floor & set(CAPS.values()) and all(decoration[x+y*w] for x,y in CAPS.values()),
         "an external approach, ocean exit, cave or breakable-rock cap opened")
    need(all(decoration[x+y*w] == CLIFF_FACE for x,y in rectangle((20,1,22,28))),
         "eastern/western sectors opened a bypass")
    remaining = set(floor)
    for name, (box, anchor) in SECTORS.items():
        intended = rectangle(box) - set(CAPS.values()) - ({(18,9)} if name == "west_isolated_beach" else set())
        need(bool(intended) and reach(anchor, floor) == intended and intended <= remaining,
             "dry sector disconnected, enlarged, or connected: " + name)
        remaining.difference_update(intended)
    need(not remaining and len(water) >= 700, "unexpected land or lost sea")
    ring = rectangle((38, 17, 46, 24)) - rectangle(SECTORS["east_south_islet"][0])
    need(all(decoration[x+y*w] == CLIFF_FACE for x,y in ring), "southern rock barrier has a breach")
    return floor, water


def load_owner():
    verify_owner(parse((HERE / "extended_registry.json").read_bytes()),
                 json.loads((HERE / "alola_lab_candidate.json").read_text(encoding="utf-8")))


def audit(frlg=None):
    load_owner()
    layers, (dry, water) = terrain()
    plan = {"size": SIZE}
    report = {"reference_id": MAP_ID, "reference_only": True, "dry_cells": len(dry),
              "marine_cells": len(water), "separated_dry_sectors": len(SECTORS),
              "sealed_caps": len(CAPS), "events": 0, "rides": 0, "allocations": 0,
              "writes": 0, "native": False, "installed": False}
    blob = map_bytes(plan, layers, 1)
    report["study_shape_sha256"] = sha256(blob).hexdigest()
    if frlg is not None:
        root = frlg.resolve(strict=True)
        need(MAP_ID not in loads(read(root,"Data/MapInfos.rxdata")), "base source already contains reference ID")
        all_cells = rectangle((0, 0, SIZE[0]-1, SIZE[1]-1))
        report.update(source_proof(root, plan, layers, all_cells - dry))
    return report


class TestStudy(unittest.TestCase):
    def replace(self, layer, point, value):
        layers, _ = terrain()
        x,y = point
        layers[layer][x+y*SIZE[0]] = value
        return layers

    def test_source_reservation_remains_reference_only(self):
        load_owner()

    def test_all_dry_sectors_round_trip_without_events(self):
        report = audit()
        self.assertEqual((report["separated_dry_sectors"],report["events"],report["writes"]), (5,0,0))
        self.assertFalse(report["native"])

    def test_perimeter_never_opens(self):
        with self.assertRaisesRegex(ValueError,"boundary"):
            check(self.replace(1,(0,12),0))

    def test_rock_border_surrounds_southern_island(self):
        with self.assertRaisesRegex(ValueError,"rock barrier"):
            check(self.replace(1,(38,20),0))

    def test_cave_is_not_a_dry_shortcut(self):
        with self.assertRaisesRegex(ValueError,"cap opened"):
            check(self.replace(1,(17,9),0))

    def test_no_artificial_land_bridge(self):
        with self.assertRaisesRegex(ValueError,"connected"):
            check(self.replace(0,(6,12),SAND[0]))

    def test_west_east_ridge_is_continuous(self):
        with self.assertRaisesRegex(ValueError,"bypass"):
            check(self.replace(1,(21,12),0))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--self-test", action="store_true")
    cli.add_argument("--frlg", type=Path)
    args = cli.parse_args()
    if args.self_test:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestStudy))
        if not result.wasSuccessful() or result.testsRun != 7:
            raise SystemExit(1)
    print("M03_ALOLA_MELEMELE_SEA_SHORE_OK " + json.dumps(audit(args.frlg), sort_keys=True))
