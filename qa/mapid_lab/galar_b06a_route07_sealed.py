"""B06a original Route 7 exterior, authored from GD02/GD05 semantic references.

One dry bridge, an optional cul-de-sac towards Route 9 Tunnel, and an inert
rival placement footprint. Coordinates are this adaptation, not official
world coordinates or an unlocked chapter. All future thresholds are capped.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7017, (62, 37)
IDENTITIES = (
    (7005, "galar:swsh:hammerlocke", "Hammerlocke", "C06"),
    (7017, "galar:swsh:route_07", "Rota 7", "R07"),
    (7018, "galar:swsh:route_08", "Rota 8", "R08"),
    (7030, "galar:swsh:route_9_tunnel", "Route 9 Tunnel", "named_area"),
)
ROLES = {".": (385, 0, 0), ",": (386, 0, 0), "P": (484, 0, 0), "D": (688, 0, 0),
         "B": (808, 15, 0), "X": (1668, 15, 0), "W": (1072, 15, 6)}
MARKS = {
    "hammerlocke": (1, 22), "west_ramp": (27, 22), "east_ramp": (34, 22),
    "rival_stand": (42, 22), "junction": (49, 22), "route08": (60, 8),
    "tunnel": (60, 29), "west_verge": (10, 27), "east_overlook": (39, 17),
}
CAPS = {"hammerlocke": (0, 22), "route08": (61, 8), "tunnel": (61, 29)}
BRIDGE = rectangle(28, 21, 33, 23)
CHANNEL = rectangle(28, 1, 33, 35) - BRIDGE
SPUR = rectangle(55, 27, 60, 30)
SPUR_MOUTH = rectangle(55, 27, 55, 30)
RIVAL_PLACEHOLDER = (42, 21)


def validate_reservations(registry, catalogue):
    entries = registry["maps"]
    for mid, key, name, source in IDENTITIES:
        check([k for k, v in entries.items() if v.get("id") == mid] == [key] and
              entries[key]["owner"] == "galar" and entries[key]["state"] == "reserved" and
              [v for v in catalogue["maps"] if v["id"] == mid or v["key"] == key] ==
              [{"id": mid, "key": key, "name": name, "source_code": source, "state": "reference_only"}],
              "requires all four exact reference-only route reservations")


def layout():
    w, h = SIZE
    rows = [["B"] * w for _ in range(h)]

    def paint(points, role):
        for x, y in points:
            check(0 < x < w-1 and 0 < y < h-1, "authored Route 7 cannot touch the sealed rim")
            rows[y][x] = "," if role == "." and (x+2*y) % 3 == 0 else role

    paint(rectangle(1, 18, 24, 29) | rectangle(22, 20, 27, 24) |
          rectangle(34, 18, 54, 30) | rectangle(36, 15, 43, 18) |
          rectangle(43, 9, 51, 22) | rectangle(45, 6, 60, 12) | SPUR, ".")
    paint(rectangle(1, 22, 27, 23) | rectangle(34, 22, 51, 23) |
          rectangle(48, 8, 50, 23) | rectangle(49, 8, 60, 9) |
          rectangle(51, 23, 53, 29) | rectangle(51, 28, 60, 29), "P")
    paint(rectangle(18, 24, 21, 26) | {RIVAL_PLACEHOLDER}, "X")
    paint(CHANNEL, "W")
    paint(BRIDGE, "D")
    return ["".join(row) for row in rows]


def compile_route(rows, proof):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= ROLES.keys() for row in rows),
          "invalid authored Route 7 model")
    xy = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)) and
          all(xy[cap] == "B" for cap in CAPS.values()), "all R07 crossings and tunnel threshold must stay sealed")
    check({p for p, role in xy.items() if role == "D"} == BRIDGE and
          {p for p, role in xy.items() if role == "W"} == CHANNEL,
          "bridge or non-transit channel changed")
    check(xy[RIVAL_PLACEHOLDER] == "X", "rival footprint stays inert, not a shortcut or event")
    check(proof["palette_slot"] == 1 and proof["archive_sha256"] == AUTHOR_ARCHIVE_SHA and
          proof["receipt"]["atlas_sha256"] == OUTSIDE_SHA, "wrong recorded Kanto Outside source")
    flags = [0] * (max(tile for tile, _, _ in ROLES.values()) + 1)
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "recorded native tile role changed")
        flags[tile] = mask
    tiles = [ROLES[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    check(dry == {p for p, role in xy.items() if ROLES[role][1] == 0},
          "native masks drifted from dry road and bridge")
    west, east, tunnel = (MARKS[k] for k in ("hammerlocke", "route08", "tunnel"))
    there, back = walk(west, dry), walk(east, dry)
    check(set(there) == set(back) == dry and set(MARKS.values()) <= dry and there[east] == back[west],
          "dry landmarks or reversible crossing disconnected")
    check(BRIDGE <= dry and (dry & {p for p in xy if 28 <= p[0] <= 33}) == BRIDGE and
          east not in walk(west, dry - BRIDGE) and west not in walk(east, dry - BRIDGE),
          "a second bridge or water shortcut bypasses the only crossing")
    check((dry & {p for p in xy if p[0] == 55 and p[1] >= 13}) == SPUR_MOUTH and
          tunnel not in walk(west, dry - SPUR_MOUTH) and east in walk(west, dry - SPUR),
          "detached tunnel cul-de-sac must remain optional and circular shortcuts are not allowed")
    check(all(cap not in dry and abs(cap[0]-MARKS[name][0]) + abs(cap[1]-MARKS[name][1]) == 1
              for name, cap in CAPS.items()) and
          sum(abs(a-b) for a, b in zip(RIVAL_PLACEHOLDER, MARKS["rival_stand"])) == 1,
          "reviewed standing points must face their closed local footprints")
    raw = map_bytes(w, h, tiles, 1)
    parsed = loads(raw)
    a = parsed.attrs
    check(parsed.name == "RPG::Map" and (a["@width"], a["@height"]) == SIZE and a["@tileset_id"] == 1 and
          a["@events"] == {} and a["@encounter_list"] == [] and
          not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "exact three-layer R07 round trip failed")
    return {"marker": "MAPID_GALAR_B06A_ROUTE07_SEALED_SOURCE_OK", "reference_map_id": MID,
            "size": SIZE, "connected_dry_tiles": len(dry), "dry_landmarks": len(MARKS),
            "dry_steps_hammerlocke_route08_each_direction": there[east],
            "dry_steps_to_sealed_tunnel": there[tunnel], "bridge_tiles": len(BRIDGE),
            "blocked_water_tiles": len(CHANNEL), "tunnel_cul_de_sac_only": True,
            "blocked_thresholds": len(CAPS), "rival_footprint_only": True,
            "new_ids": 0, "events": 0, "transfers": 0, "native": False, "installed": False,
            "map_sha256": sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), read("galar_route05_source_roles.json")

    def alter(self, point, role):
        x, y = point
        line = self.rows[y]
        self.rows[y] = line[:x] + role + line[x+1:]

    def test_deterministic_bridge_and_optional_tunnel_approach(self):
        r = compile_route(self.rows, self.proof)
        self.assertEqual(r, compile_route(layout(), self.proof))
        self.assertEqual((r["bridge_tiles"], r["blocked_thresholds"], r["events"]), (18, 3, 0))
        self.assertTrue(r["tunnel_cul_de_sac_only"])
        self.assertFalse(r["native"] or r["installed"])

    def test_refuse_opening_any_city_route_or_tunnel_cap(self):
        for p in CAPS.values():
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, "must stay sealed"):
                self.rows = layout()
                self.alter(p, "P")
                compile_route(self.rows, self.proof)

    def test_refuse_a_second_bridge_or_removing_a_deck_tile(self):
        for p, replacement in (((29, 10), "D"), ((29, 22), "W")):
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, "bridge or non-transit"):
                self.rows = layout()
                self.alter(p, replacement)
                compile_route(self.rows, self.proof)

    def test_refuse_tunnel_spur_extension_into_upper_route(self):
        self.alter((55, 26), "P")
        with self.assertRaisesRegex(ValueError, "cul-de-sac"):
            compile_route(self.rows, self.proof)

    def test_refuse_open_rival_placeholder_or_wrong_tile_physics(self):
        self.alter(RIVAL_PLACEHOLDER, "P")
        with self.assertRaisesRegex(ValueError, "stays inert"):
            compile_route(self.rows, self.proof)
        bad = deepcopy(self.proof)
        bad["roles"]["1072"][0] = 0
        with self.assertRaisesRegex(ValueError, "tile role changed"):
            compile_route(layout(), bad)

    def test_refuse_relabeling_tunnel_or_early_state(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        validate_reservations(reg, cat)
        reg["maps"]["galar:swsh:route_9_tunnel"]["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "reference-only"):
            validate_reservations(reg, cat)


if __name__ == "__main__":
    validate_reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_route(layout(), read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
