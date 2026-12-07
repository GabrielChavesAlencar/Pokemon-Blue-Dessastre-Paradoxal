"""A07g: author only the southern sidewalk and Center forecourt of Levincia."""
from collections import deque
import json
import unittest

import paldea_a07f_east_two_approach as earlier

art, cabo = earlier.art, earlier.cabo
ID, KEY, W, H = 8005, "paldea:sv:levincia", 46, 28
STONE, CAP = earlier.STONE, earlier.CAP
EXPECTED_P11 = "dd2c3ca26cb5ca65da87c62b036328627115eeb39fce4ca85a6fb741f195ea31"
COAST_X = 38
APRON = (11, 25)
CENTER = (29, 14)
BOARDWALK = (35, 17)
MARKS = {"south_bridge_apron": APRON, "center_forecourt": CENTER,
         "coast_viewing_walkway": BOARDWALK, "north_city_turnaround": (17, 4)}
CAPS = {
    "south_bridge_unpaired": {(10, H - 1), (11, H - 1), (12, H - 1)},
    "central_city_unmapped": {(16, 0), (17, 0), (18, 0)},
    "coast_not_an_exit": {(COAST_X, 16), (COAST_X, 17), (COAST_X, 18)},
}
ROADS = ((10,12,17,26), (10,33,16,18), (16,18,3,16),
         (26,32,13,16), (32,36,16,19))
# Planters distinguish the central sidewalk from the Center's forecourt.
PLANTERS = {(14,15), (14,19), (19,15), (19,19), (24,15), (24,19), (31,20)}
CENTER_ORIGIN = (26, 9)
CENTER_LAYOUT = art.STAMPS["center"]


def idx(point):
    return point[0] + W * point[1]


def geometry():
    ground = [385 + (x + y * 2 + x * y) % 5 for y in range(H) for x in range(W)]
    walls, details = [0] * (W * H), [0] * (W * H)
    for x, y in earlier.rect((0, W-1, 0, H-1)):
        if x in (0, W-1) or y in (0, H-1) or x >= COAST_X:
            walls[idx((x,y))] = STONE
    for street in ROADS:
        for x, y in earlier.rect(street):
            n = idx((x,y))
            cabo.need(walls[n] == 0, "sidewalk overlaps coast or border")
            ground[n] = art.STREET[(x + y * 3) % 4]
    for x,y in PLANTERS:
        n = idx((x,y))
        cabo.need(not walls[n] and ground[n] in range(385,390), "planter overlaps sidewalk")
        walls[n] = STONE
    for y, row in enumerate(CENTER_LAYOUT, CENTER_ORIGIN[1]):
        for x, tile in enumerate(row, CENTER_ORIGIN[0]):
            n = idx((x,y))
            if tile:
                cabo.need(not walls[n] and ground[n] in range(385,390), "Center intersects a walkway")
                walls[n], details[n] = STONE, tile
    for group in CAPS.values():
        for p in group:
            n = idx(p)
            cabo.need(walls[n] == STONE, "cap belongs only on a previously sealed edge")
            walls[n] = CAP
    return [ground, walls, details]


def verify(planes, receipt):
    ground, walls, details = planes
    cabo.need(all(len(p) == W * H for p in planes), "malformed terrain")
    p = {int(k): value for k, value in receipt["passage"].items()}
    priority = {int(k): value for k,value in receipt["priority"].items()}
    cabo.need(receipt["palette_id"] == 1 and receipt["table_sha256"] == cabo.TABLE_HASHES
              and all(v == 0 or v in p and v in priority for layer in planes for v in layer),
              "wrong or unproven native tile data")
    cabo.need(all(ground), "empty ground")

    def can_walk(pos, mask=15):
        x, y = pos
        return (0 <= x < W and 0 <= y < H
                and not any(v and p[v] & mask for v in (layer[idx(pos)] for layer in planes)))

    def visit(seed):
        cabo.need(can_walk(seed), "blocked landmark")
        queue, seen = deque([seed]), {seed:0}
        while queue:
            x,y = pos = queue.popleft()
            for dx,dy,b1,b2 in cabo.DIR:
                end = x+dx,y+dy
                if end not in seen and can_walk(pos,b1) and can_walk(end,b2):
                    seen[end] = seen[pos]+1
                    queue.append(end)
        return seen

    for x,y in earlier.rect((0,W-1,0,H-1)):
        if x in (0,W-1) or y in (0,H-1) or x >= COAST_X:
            cabo.need(not any(can_walk((x,y),mask) for mask in (1,2,4,8)), "opened border or coast")
        if details[idx((x,y))]:
            cabo.need(walls[idx((x,y))] == STONE and not can_walk((x,y)), "Center became walkable")
    cabo.need(all(walls[idx(pt)] == STONE for pt in PLANTERS), "planter lost its fixed footprint")
    for role, points in CAPS.items():
        cabo.need(all(walls[idx(q)] == CAP for q in points), "altered cap " + role)
    reached=visit(APRON)
    cabo.need(set(reached) == {pt for pt in earlier.rect((1,W-2,1,H-2)) if can_walk(pt)},
              "isolated interior cell")
    for label, pos in MARKS.items():
        cabo.need(pos in reached and visit(pos).get(APRON) == reached[pos], "missing dry return " + label)
    return len(reached), reached[CENTER]


def verify_reference(registry, catalog, ref):
    case = {"key": KEY, "name": "Levincia", "source_code": "C06",
            "id": ID, "state": "reference_only"}
    row = registry["maps"].get(KEY, {})
    cabo.need(cabo.validate(registry).get(ID) == KEY and
              (row.get("owner"), row.get("state"), row.get("evidence")) ==
              ("paldea", "reserved", cabo.PLAN) and catalog["owner"] == "paldea" and
              [m for m in catalog["maps"] if m["id"] == ID or m["key"] == KEY] == [case],
              "C06 reservation changed")
    cabo.need(ref["ids"]["levincia"] == ID and ref["ids"]["area_two"] == earlier.ID and
              ref["routes"]["area-two_to_levincia"]["endpoints"] is None,
              "an unverified crossing must not be asserted")


def proof():
    palette = cabo.json_read(earlier.PALETTE)
    verify_reference(cabo.json_read(cabo.HERE/"extended_registry.json"),
                     cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"),
                     cabo.json_read(cabo.HERE/"paldea_a07b_east_one_reference.json"))
    old = earlier.proof()
    cabo.need(old["sha256"] == EXPECTED_P11 and not old["installed"] and not old["transfers"],
              "Area Two isolated candidate changed")
    p = geometry()
    floor, distance = verify(p, palette)
    blob = cabo.pack({"width":W,"height":H},1,p)
    map = cabo.loads(blob).attrs
    cabo.need((map["@width"],map["@height"],map["@tileset_id"]) == (W,H,1)
              and not any(map[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(map["@data"],3,W,H,3) == tuple(v for layer in p for v in layer),
              "malformed isolated round-trip")
    return {"map_reference":ID,"size":[W,H],"dry_cells":floor,"landmarks":len(MARKS),
            "steps_each_way_to_center_forecourt":distance,"closed_directions":len(CAPS),
            "area_two_sha_unchanged":old["sha256"],"sha256":cabo.sha(blob),
            "maps_allocated":0,"events":0,"transfers":0,"files_written":0,
            "installed":False,"native_gameplay_tested":False}


class A07g(unittest.TestCase):
    def setUp(self):
        self.planes=geometry()
        self.palette=cabo.json_read(earlier.PALETTE)

    def test_width_and_native_round_trip(self):
        report=proof()
        self.assertEqual(report,proof())
        self.assertGreater(report["dry_cells"],800)
        self.assertEqual(report["closed_directions"],3)

    def test_no_bridge_or_north_exit(self):
        for position in ((11,H-1),(17,0)):
            with self.subTest(position=position), self.assertRaisesRegex(ValueError,"opened border"):
                grid=geometry()
                grid[1][idx(position)]=0
                verify(grid,self.palette)

    def test_no_dry_coast(self):
        self.planes[1][idx((COAST_X+2,19))]=0
        with self.assertRaisesRegex(ValueError,"opened border or coast"):
            verify(self.planes,self.palette)

    def test_center_has_no_open_footprint(self):
        pos=next( (i%W,i//W) for i,tile in enumerate(self.planes[2]) if tile)
        self.planes[1][idx(pos)]=0
        with self.assertRaisesRegex(ValueError,"Center became walkable"):
            verify(self.planes,self.palette)

    def test_reference_cannot_pair_the_seam(self):
        ref=cabo.json_read(cabo.HERE/"paldea_a07b_east_one_reference.json")
        ref["routes"]["area-two_to_levincia"]["endpoints"]=[[38,0],[11,H-1]]
        with self.assertRaisesRegex(ValueError,"unverified crossing"):
            verify_reference(cabo.json_read(cabo.HERE/"extended_registry.json"),
                             cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"),ref)

    def test_different_palette_cannot_enter(self):
        self.palette["palette_id"]=17
        with self.assertRaisesRegex(ValueError,"unproven native tile"):
            verify(self.planes,self.palette)


if __name__ == "__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(A07g))
    if not result.wasSuccessful() or result.testsRun!=6:
        raise SystemExit(1)
    print("MAPID_PALDEA_A07G_LEVINCIA_SOUTH_FORECOURT_OK "+json.dumps(proof(),sort_keys=True))
