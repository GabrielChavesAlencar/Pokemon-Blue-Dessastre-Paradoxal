from pathlib import Path
import struct
import unittest
from types import SimpleNamespace

from kalos_opening_bundle import opening_layouts
from server.ruby_marshal import RubyData, loads
from qa.kalos_r12_corridor import prepare as c

def create_fixture(*, water_tag=6, water_mask=15, priority=0):
    authors = opening_layouts(coumarine_coast_mode=True)
    chosen = [authors[name] for name in c.IDS]
    tiles = {tile for map_spec in chosen for row in map_spec["local_tile_slots"]
             for cell in row for tile in ((cell,) if type(cell) is int else cell)}
    n = max(tiles) + 1
    water, grass = 1072, 386
    passage, terrain, layers = [0] * n, [0] * n, [0] * n
    for tile in (808, 809, water):
        passage[tile] = 15
    passage[water] = water_mask
    terrain[water], terrain[grass] = water_tag, 2
    layers[water] = priority
    def wrap(cells):
        return RubyData("Table", struct.pack("<5i", 1, n, 1, 1, n) + struct.pack(f"<{n}H", *cells))
    attrs = {"@priorities": wrap(layers), "@autotile_names": []}
    return [SimpleNamespace(attrs=attrs)], (0, wrap(passage).data, n, tiles | {water, grass}, "fixture", wrap(terrain))

def script(page):
    return [cmd.attrs["@parameters"][0].decode("ascii")
            for cmd in page.attrs["@list"] if cmd.attrs["@code"] == 355]

class SourceCorridor(unittest.TestCase):
    def test_actual_generator_emits_six_portals_and_one_native_mega_gate(self):
        maps, report = c.compose(Path("."), *create_fixture())
        self.assertEqual(report["status"], "DETACHED_GEOMETRY_ONLY")
        self.assertEqual(set(maps), {f"Map{idx}.rxdata" for idx in c.IDS.values()})
        self.assertEqual(report["terrain"], {"tile": 1072, "terrain_tag": 6, "required_native_vehicle": "SURF"})
        self.assertEqual(len(report["ports"]), 6)
        self.assertTrue(report["original_grass"]["count"] > 0)
        for p in report["ports"]:
            self.assertIn((p["from"], p["target"]), c.EDGES)
            m = loads(maps[f"Map{c.IDS[p['from']]}.rxdata"])
            (page,) = m.attrs["@events"][p["event"]].attrs["@pages"]
            ops = page.attrs["@list"]
            transfers = [op for op in ops if op.attrs["@code"] == 201]
            self.assertEqual(len(transfers), 1)
            self.assertEqual(transfers[0].attrs["@parameters"][1:5],
                             [c.IDS[p["target"]], *p["arrival"], p["arrival_direction"]])
            if (p["from"], p["target"]) == (c.TOWN, c.WEST):
                self.assertEqual(ops[0].attrs["@parameters"], [12, b"BlueKalosRoute12Surf.route_open?(true)"])
                self.assertEqual(script(page), ["BlueKalosRoute12Surf.route_blocked(true)"])
                self.assertEqual(transfers[0].attrs["@indent"], 1)
            else:
                self.assertEqual([op.attrs["@code"] for op in ops], [201, 0])
                self.assertEqual(transfers[0].attrs["@indent"], 0)
        a = loads(maps[f"Map{c.IDS[c.TOWN]}.rxdata"])
        b = loads(maps[f"Map{c.IDS[c.WEST]}.rxdata"])
        self.assertEqual(script(a.attrs["@events"][1701].attrs["@pages"][0]), ["BlueKalosRoute12Surf.give_hm(true)"])
        self.assertEqual(script(b.attrs["@events"][1701].attrs["@pages"][0]), ["BlueKalosRoute12Surf.lapras(true)"])

    def test_both_ways_need_one_real_water_leg(self):
        _, report = c.compose(Path("."), *create_fixture())
        self.assertEqual(len(report["shore_plans"]), 2)
        for plan in report["shore_plans"].values():
            self.assertEqual(sum(step["kind"] == "start_surf" for step in plan), 1)
            self.assertEqual(sum(step["kind"] == "leave_surf" for step in plan), 1)
            self.assertTrue(any(step["kind"] == "surf" for step in plan))
            self.assertTrue(all(abs(a["from"][0] - a["to"][0]) + abs(a["from"][1] - a["to"][1]) == 1 for a in plan))
        with self.assertRaisesRegex(ValueError, "walk-only"):
            c.plan_crossing((0, 0), (2, 0), {(0, 0),(1, 0),(2, 0)}, {(1, 1)})
        with self.assertRaisesRegex(ValueError, "single contiguous"):
            c.plan_crossing((0, 0), (4, 0), {(0, 0),(2, 0),(4, 0)}, {(1, 0),(3, 0)})

    def test_wrong_water_class_cannot_be_rendered_as_passable_or_surfable(self):
        for option in ({"water_tag": 8}, {"water_mask": 0}, {"priority": 1}):
            with self.subTest(**option), self.assertRaisesRegex(ValueError, "água nativa"):
                c.compose(Path("."), *create_fixture(**option))

if __name__ == "__main__":
    unittest.main()
