"""Original shallow dry approach to the Ruins of Life; no puzzle or sanctuary."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_akala_outskirts_dry import identities, receipt as outskirts_receipt
from alola_verdant_trial_gallery import distances, verified_native_tables
from galar_postwick_pilot import HERE, dry_cells, loads, map_bytes, safe_file, table_values

REF, SIZE = 6053, (24, 23)
ENTRY, ENTRY_CAP = (12, 21), (12, 22)
FACE, WALL = (12, 6), (12, 5)
WEST, EAST = (8, 8), (17, 8)
FLOOR, RIM, MASONRY, PIER = 610, 494, 557, 565
ROLE = {610: (0, 0, 0), 494: (15, 0, 0), 557: (15, 0, 0), 565: (15, 0, 0)}
OUTSKIRTS_SHA = "e14eea42edff122ef8d00e0aa90fa8092e26fd1965be92a43e4ba6983533f590"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def box(x0, y0, x1, y1):
    return {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


LOW = box(11, 20, 13, 21) | box(9, 16, 15, 20)
THROAT = box(11, 10, 13, 16)
UPPER = box(8, 7, 17, 10) | box(9, 6, 16, 6)
PIERS = {(9, 9), (16, 9), (10, 11), (14, 11)}
CUT = box(11, 13, 13, 13)
DRY = (LOW | THROAT | UPPER) - PIERS
W, H = SIZE
GRID = box(0, 0, W - 1, H - 1)
EDGE = GRID - box(1, 1, W - 2, H - 2)


def build():
    base = []
    for y in range(H):
        for x in range(W):
            p = (x, y)
            base.append(FLOOR if p in DRY else RIM if p in EDGE else PIER if p in PIERS else MASONRY)
    return base + [0] * (2 * W * H)


def inspect(cells):
    need(len(cells) == 3 * W * H and not any(cells[W * H:]), "unexpected upper layer")
    get = lambda p: cells[p[0] + p[1] * W]
    need(all(get(p) == RIM for p in EDGE) and get(ENTRY_CAP) == RIM, "outskirts rim opened")
    need(all(get((x,5)) == MASONRY for x in range(1,W-1)) and get(WALL) == MASONRY,
         "northern cutoff opened")
    need({p for p in GRID if get(p) == PIER} == PIERS, "inert masonry piers altered")
    need(all(get(p) in ROLE for p in GRID), "unreviewed terrain role")
    dry = {p for p in GRID if get(p) == FLOOR}
    rows = distances(ENTRY, dry)
    need(dry == DRY and rows.keys() == dry, "interior dry footprint or return route changed")
    need({FACE, WEST, EAST} <= dry and {FACE,WEST,EAST}.isdisjoint(distances(ENTRY,dry-CUT)),
         "entry throat bypass")
    need(FACE in distances(ENTRY,dry-{WEST,EAST}) and not any(y < WALL[1] for _,y in dry),
         "optional wall overlooks mandatory or missing cutoff")
    need(all(rows[p] == distances(p,dry)[ENTRY] for p in (FACE,WEST,EAST)), "walk is not reversible")
    return len(dry), tuple(rows[p] for p in (FACE,WEST,EAST))


def receipt(source=None, cells=None):
    identities()
    cells = build() if cells is None else cells
    dry, steps = inspect(cells)
    if source is not None:
        ix = loads(safe_file(source.resolve(strict=True), "Data/MapInfos.rxdata", 8_000_000))
        need({6052,REF}.isdisjoint(ix), "unexpected stock 6052/6053 assignment")
        passages, priorities, tags = verified_native_tables(source)
        need(set(cells)-{0} == set(ROLE) and
             all((passages[i], priorities[i], tags[i]) == role for i, role in ROLE.items()),
             "Kanto Caves tile-role mismatch")
        need(dry_cells(*SIZE, cells, passages) == DRY, "native dry collision differs")
    raw = map_bytes(*SIZE, cells, 6)
    m=loads(raw)
    a=m.attrs
    need(m.name == "RPG::Map" and (a["@width"], a["@height"],a["@tileset_id"]) == (*SIZE,6)
         and table_values(a["@data"])[1] == tuple(cells) and a["@events"] == {}
         and not a["@encounter_list"] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "serialization or dormant gate contract changed")
    prior = outskirts_receipt(source)
    need(prior["sha256"] == OUTSKIRTS_SHA and prior["memorial_preserved"] and not prior["transfers"],
         "Outskirts or Memorial changed")
    return {"reference":REF,"size": SIZE,"dry_connected":dry,"solid_piers":len(PIERS),
            "entry_throat_cells":len(CUT),"steps_each_way_to_cutoff_and_wall_overlooks":steps,
            "outskirts_6052_preserved":True,"memorial_preserved":True,
            "palette_cells_audited":W*H if source is not None else 0,"events":0,"transfers":0,
            "installed":False,"native":False,"new_ids":0,"altar_or_puzzle":False,"sha256":sha256(raw).hexdigest()}


class Checks(unittest.TestCase):
    def setUp(self):
        self.cells = build()

    def put(self, p, value):
        self.cells[p[0]+p[1]*W] = value

    def test_reversible_dry_route(self):
        r=receipt(cells=self.cells)
        self.assertEqual(r["steps_each_way_to_cutoff_and_wall_overlooks"],(15,17,18))
        self.assertEqual(r["dry_connected"],99)
        self.assertTrue(r["outskirts_6052_preserved"] and r["memorial_preserved"])
        self.assertFalse(r["events"] or r["transfers"] or r["altar_or_puzzle"])

    def test_south_opening_rejected(self):
        self.put(ENTRY_CAP,FLOOR)
        with self.assertRaisesRegex(ValueError,"rim"):
            inspect(self.cells)

    def test_north_floor_or_pier_is_not_the_cutoff(self):
        for tile in (FLOOR, PIER):
            self.put(WALL,tile)
            with self.assertRaisesRegex(ValueError,"cutoff"):
                inspect(self.cells)

    def test_flank_bypass_rejected(self):
        self.put((10,13),FLOOR)
        with self.assertRaisesRegex(ValueError,"footprint"):
            inspect(self.cells)

    def test_unknown_water_role_rejected(self):
        self.put(FACE,505)
        with self.assertRaisesRegex(ValueError,"role"):
            inspect(self.cells)


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Checks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_RUINS_OF_LIFE_DRY_ENTRY_OK " + json.dumps(receipt(args.frlg),sort_keys=True))
