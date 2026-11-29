"""Independent checks for the documentation-only Kalos corridor fixture."""
import copy
import json
from pathlib import Path
import unittest


FIXTURE = (Path(__file__).resolve().parents[1] / "docs" / "kalos"
           / "KA02_CORREDOR_PROTOTIPO.json")
CHAIN = ("QUARTO", "TERREO", "VANIVILLE", "R01", "AQUACORDE", "R02",
         "FLORESTA", "R03", "SANTALUNE", "GINASIO")
EDGES = {frozenset(edge) for edge in zip(CHAIN, CHAIN[1:])}
EDGES.add(frozenset(("SANTALUNE", "CENTRO")))
MILESTONES = {"AQUACORDE", "FLORESTA", "SANTALUNE", "CENTRO", "GINASIO"}


def neighbors(point):
    x, y = point
    return ((x-1, y), (x+1, y), (x, y-1), (x, y+1))


def flood(point, walkable):
    visited, stack = {point}, [point]
    while stack:
        for neighbor in neighbors(stack.pop()):
            if neighbor in walkable and neighbor not in visited:
                visited.add(neighbor)
                stack.append(neighbor)
    return visited


class SymbolicCorridor(unittest.TestCase):
    def setUp(self):
        self.layout = json.loads(FIXTURE.read_text(encoding="utf8"))

    def verify(self, layout):
        self.assertEqual(set(layout), set(CHAIN) | {"CENTRO"})
        for name, area in layout.items():
            fields = {"grid", "ports", "optional_milestone"}
            if name == "QUARTO":
                fields.add("new_game_spawn")
            self.assertEqual(set(area), fields)
            grid = area["grid"]
            self.assertTrue(grid and grid[0])
            self.assertTrue(all(len(row) == len(grid[0]) for row in grid))
            self.assertTrue(all(set(row) <= set("#.ABCDRS") for row in grid))
            walkable, exits = set(), set()
            for y, row in enumerate(grid):
                for x, tile in enumerate(row):
                    if tile == ".":
                        walkable.add((x, y))
                    elif tile != "#":
                        exits.add((x, y))
            expected = {next(iter(edge - {name})) for edge in EDGES if name in edge}
            ports = area["ports"]
            self.assertEqual(set(ports), expected, name)
            triggers, landings = set(), set()
            for dest, port in ports.items():
                self.assertIn(name, layout[dest]["ports"])
                self.assertEqual(set(port), {"trigger", "standing"})
                trigger, standing = (tuple(port[k]) for k in ("trigger", "standing"))
                self.assertIn(trigger, exits)
                self.assertIn(standing, walkable)
                self.assertIn(standing, neighbors(trigger))
                triggers.add(trigger)
                landings.add(standing)
            self.assertEqual(triggers, exits)
            self.assertEqual(len(triggers), len(ports))
            self.assertEqual(len(landings), len(ports))
            milestone = area["optional_milestone"]
            self.assertEqual(milestone is not None, name in MILESTONES)
            if milestone is not None:
                self.assertIn(tuple(milestone), walkable)
                self.assertNotIn(tuple(milestone), landings)
                landings.add(tuple(milestone))
            if name == "QUARTO":
                spawn = tuple(area["new_game_spawn"])
                self.assertIn(spawn, walkable)
                self.assertNotIn(spawn, landings)
                landings.add(spawn)
            for start in landings:
                self.assertTrue(landings <= flood(start, walkable), name)

    def test_corridor(self):
        self.verify(self.layout)

    def test_reject_one_way_connector(self):
        changed = copy.deepcopy(self.layout)
        del changed["VANIVILLE"]["ports"]["R01"]
        with self.assertRaises(AssertionError):
            self.verify(changed)

    def test_reject_arrival_on_trigger(self):
        changed = copy.deepcopy(self.layout)
        port = changed["SANTALUNE"]["ports"]["GINASIO"]
        port["standing"] = port["trigger"]
        with self.assertRaises(AssertionError):
            self.verify(changed)

    def test_reject_isolated_landing(self):
        changed = copy.deepcopy(self.layout)
        area = changed["R01"]
        x, y = area["ports"]["VANIVILLE"]["standing"]
        for xx, yy in neighbors((x,y)):
            row = area["grid"][yy]
            if row[xx] == ".":
                area["grid"][yy] = row[:xx] + "#" + row[xx+1:]
        with self.assertRaises(AssertionError):
            self.verify(changed)

    def test_reject_spawn_isolated_from_stairs(self):
        changed = copy.deepcopy(self.layout)
        room = changed["QUARTO"]
        x, y = room["new_game_spawn"]
        for xx, yy in neighbors((x, y)):
            row = room["grid"][yy]
            self.assertNotIn(row[xx], "ABCDRS")
            room["grid"][yy] = row[:xx] + "#" + row[xx+1:]
        with self.assertRaisesRegex(AssertionError, "QUARTO"):
            self.verify(changed)
