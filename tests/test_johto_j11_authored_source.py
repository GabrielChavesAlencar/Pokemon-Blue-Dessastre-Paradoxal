"""Read actual authored layout/roster facts. Paths are not native traversal proof."""
import sys
import unittest
from pathlib import Path
from collections import deque

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from johto_burned_tower import BASEMENT, BEASTS, COUNTERS, LAYOUT as TOWER_LAYOUT, _point as tower_point
from johto_morty_gym import LAYOUT, MORTY, TEAMS, TEAMS_BY_MODE, _pbs, _point


def reachable(layout, start, blocked):
    reached, frontier = {start}, deque([start])
    while frontier:
        x, y = frontier.popleft()
        for a, b in ((x - 1,y),(x + 1,y),(x,y - 1),(x,y + 1)):
            if (0 <= b < len(layout) and 0 <= a < len(layout[b]) and layout[b][a] not in blocked
                    and (a,b) not in reached):
                reached.add((a,b))
                frontier.append((a,b))
    return reached


class JohtoJ11AuthoredSourceTests(unittest.TestCase):
    def test_three_unique_burned_actors_and_path_checkpoint_at_authored_tiles(self):
        actors = {key:tower_point(BASEMENT,mark) for key, mark in BEASTS.items()}
        self.assertEqual(actors, {"RAIKOU":(5,2), "ENTEI":(9,2), "SUICUNE":(13,2)})
        basement = reachable(TOWER_LAYOUT[BASEMENT],tower_point(BASEMENT,"I"),set("#AES"))
        for x,y in actors.values():
            self.assertTrue(any(point in basement for point in ((x - 1,y),(x + 1,y),(x,y - 1),(x,y + 1))))
        self.assertEqual(COUNTERS, ("QUILAVA", "CROCONAW", "BAYLEEF"))
        self.assertEqual(_point("C"), (7,2))
        path = reachable(LAYOUT, _point("I"), set("#!"))
        self.assertIn(_point("C"), path)
        self.assertIn(_point("X"), path)
        self.assertIn(_point("M"), path)

    def test_exact_normal_and_master_morty_pbs_ids_and_distinct_species(self):
        species = {species for roster in TEAMS_BY_MODE for species, _ in roster}
        result = _pbs({}, {}, species)[TEAMS].decode("utf-8")
        self.assertEqual([line for line in result.splitlines() if line.startswith("[")],
                         [f"[{MORTY},Morty]", f"[{MORTY},Morty,1]"])
        left, right = result.split(f"[{MORTY},Morty,1]")
        self.assertNotIn("MISDREAVUS", left)
        self.assertIn("Pokemon = MISDREAVUS,20", right)
