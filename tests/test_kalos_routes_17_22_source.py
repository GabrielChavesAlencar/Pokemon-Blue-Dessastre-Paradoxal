"""Check actual authored R17/R22 source. Not a native movement test."""
from collections import deque
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
import kalos_dendemille as dendemille
import kalos_final_routes as final
import kalos_route17_trail as snow
import kalos_snowbelle_approach as snowbelle
from build_johto_events import event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain


def dry_floor(spec):
    return {(x, y) for y, row in enumerate(spec["local_tile_slots"])
            for x, value in enumerate(row)
            if value in (OUTDOOR["ground"], OUTDOOR["path"])}


def neighbours(point):
    x, y = point
    return {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}


def reach(start, floor):
    if start not in floor:
        raise AssertionError(f"Initial tile is outside authored dry geometry: {start}")
    todo, seen = deque([start]), {start}
    while todo:
        for pt in neighbours(todo.popleft()) & (floor - seen):
            seen.add(pt)
            todo.append(pt)
    return seen


def ops(page):
    return [(c.attrs["@code"], c.attrs["@parameters"]) for c in page.attrs["@list"]]


class KalosSourceRouteTests(unittest.TestCase):
    def assert_links(self, graph, edges):
        for a, b in edges:
            for source, target in ((a, b), (b, a)):
                spec = graph[source]
                port = spec["links"][target]
                trigger, standing = tuple(port["trigger"]), tuple(port["standing"])
                self.assertIn(trigger, neighbours(standing))
                self.assertTrue({trigger, standing} <= dry_floor(spec), (source, target))

    def test_r17_authored_path_is_reversible_and_stops_at_deep_snow(self):
        graph = dendemille.layouts({"R15": Terrain(37, 25).layout()})
        graph.update(snow.layouts(graph))
        self.assert_links(graph, snow.EDGES)
        self.assertEqual(snow.EDGES, (("DENDEMILLE", "R17_PORTAO"), ("R17_PORTAO", "R17_TRILHA_BAIXA")))
        gate, trail = graph["R17_PORTAO"], graph["R17_TRILHA_BAIXA"]
        self.assertEqual(set(trail["links"]), {"R17_PORTAO"})
        station_reach = reach(tuple(gate["links"]["DENDEMILLE"]["standing"]), dry_floor(gate))
        self.assertIn(tuple(gate["links"]["R17_TRILHA_BAIXA"]["trigger"]), station_reach)
        path_reach = reach(tuple(trail["links"]["R17_PORTAO"]["standing"]), dry_floor(trail))
        self.assertIn(tuple(trail["landmarks"]["plato_seco"]), path_reach)
        self.assertNotIn(tuple(trail["landmarks"]["frente_neve_profunda"]), dry_floor(trail))
        for area in ("R17_PORTAO", "R17_TRILHA_BAIXA"):
            spec = graph[area]
            obj = ruby("RPG::Map", events={})
            rows = snow.bind(obj, area, dry_floor(spec), tuple(spec["links"].values()), "")
            self.assertEqual(len(rows), 2)
            self.assertFalse(any(code == 201 for e in obj.attrs["@events"].values()
                                 for page in e.attrs["@pages"] for code, _ in ops(page)))

    def test_real_r17_and_r22_gates_guard_the_native_transfer(self):
        for module, namespace in ((snow, b"BlueKalosRoute17Trail"), (final, b"BlueKalosFinalRoutes")):
            with self.subTest(module=module.__name__):
                # Local, synthetic test coordinate and target. No MapID claim.
                page = event_page(warp=(31, 5, 2), touch=True)
                native_payload = ops(page)[0][1].copy()
                module.gate(page)
                self.assertEqual([code for code, _ in ops(page)], [111, 201, 0, 411, 355, 0, 412, 0])
                self.assertEqual(ops(page)[0][1], [12, namespace + b".open?"])
                self.assertEqual(ops(page)[1][1], native_payload)
                self.assertEqual(ops(page)[4][1], [namespace + b".blocked"])

    def test_r22_source_has_a_dry_return_and_a_sealed_unverified_waterfall(self):
        graph = snowbelle.layouts({"COURIWAY": Terrain(37, 25).layout()})
        graph.update(final.layouts(graph))
        self.assert_links(graph, final.EDGES)
        for area, one, other in (("R21", "SNOWBELLE", "PORTICO_R21_R22"),
                                 ("PORTICO_R21_R22", "R21", "R22")):
            spec = graph[area]
            self.assertIn(tuple(spec["links"][other]["trigger"]),
                          reach(tuple(spec["links"][one]["standing"]), dry_floor(spec)))
        spec = graph["R22"]
        self.assertEqual(set(spec["links"]), {"PORTICO_R21_R22"})
        dry = dry_floor(spec)
        local = reach(tuple(spec["links"]["PORTICO_R21_R22"]["standing"]), dry)
        self.assertIn(final.LOWER_LANDING, local)
        self.assertNotIn(final.UPPER_EXIT, local)
        self.assertFalse(dry & (final.BODY | {final.CREST}))
        sheet = (1, b"", 384, set(), "", None)
        terrain, amended_sheet, report = final.waterfall_layout(
            spec, sheet, [None, ruby("RPG::Tileset")], None,
            lambda *_: self.fail("missing source must not probe arbitrary assets"),
        )
        self.assertIs(terrain, spec)
        self.assertIs(amended_sheet, sheet)
        self.assertEqual(report["status"], "SEALED_NO_NATIVE_TERRAIN")
        obj = ruby("RPG::Map", events={})
        rows = final.bind(obj, "R22", dry, tuple(spec["links"].values()), "", 31, report)
        self.assertEqual([r["name"] for r in rows], ["FINAL_R22_WATERFALL_NOTICE"])
        self.assertEqual(ops(obj.attrs["@events"][4902].attrs["@pages"][0])[0],
                         (355, [b"BlueKalosFinalRoutes.waterfall_post(false)"]))
        self.assertFalse({4901, 4903} & obj.attrs["@events"].keys())

    def test_readiness_cannot_be_replaced_by_using_a_missing_species(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            # Verify an actual generator refuses absent base data; it is not
            # fed fake species just to call the resulting game playable.
            with self.assertRaisesRegex(ValueError, "Espécies"):
                snow.fragments(base, {"R17_TRILHA_BAIXA": 31})
            with self.assertRaisesRegex(ValueError, "Espécies"):
                final.fragments(base, {"R21": 32, "R22": 33})


if __name__ == "__main__":
    unittest.main()
