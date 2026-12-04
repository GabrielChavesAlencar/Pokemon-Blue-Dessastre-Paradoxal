"""Local approach topology tests; no new cross-map doors are inferred."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
from johto_j19_dry_candidates import Surface
from johto_j19_approach_candidates import _approach_trace, _walk, inspect_approaches, local_approach_candidates


def corridor():
    dry = {(x, 2): 0 for x in range(1, 8)}
    dry.update({(6, 1): 0, (6, 3): 0, (0, 2): 15, (1, 1): 15, (1, 3): 15})
    return Surface((8, 5), dry)


class JohtoApproachCandidatesTests(unittest.TestCase):
    def test_fixture_has_one_local_turning_route_and_both_directions(self):
        surface = corridor()
        result = local_approach_candidates(surface)
        self.assertFalse(result["verified_native_door"])
        self.assertEqual(result["reversible_local_candidates"], 1)
        entry = result["sample"][0]
        self.assertEqual(entry["terminal"], (1, 2))
        self.assertEqual(entry["local_anchor"], (6, 2))
        self.assertEqual(entry["path"], tuple((x, 2) for x in range(1, 7)))
        graph = _walk(surface)
        self.assertTrue(all(src in graph[dst] and dst in graph[src]
                            for src, dst in zip(entry["path"][:-1], entry["path"][1:], strict=True)))

    def test_split_corridor_does_not_fake_a_turning_route(self):
        surface = corridor()
        surface.dry_mask[(3, 2)] = 2
        self.assertIsNone(_approach_trace(_walk(surface), (1, 2)))
        result = local_approach_candidates(surface)
        self.assertEqual(result["reversible_local_candidates"], 0)

    def test_unknown_layers_not_counted_as_wall_evidence(self):
        surface = corridor()
        for pos in ((0, 2), (1, 1), (1, 3)):
            del surface.dry_mask[pos]
        result = local_approach_candidates(surface)
        self.assertGreater(result["degree_one_endpoints"], 0)
        self.assertEqual(result["wall_adjacent_endpoints"], 0)
        self.assertEqual(result["reversible_local_candidates"], 0)

    def test_rejects_unverified_previous_author_receipt(self):
        with self.assertRaisesRegex(ValueError, "No previous exact"):
            inspect_approaches({}, [], (), {"status": "fake", "can_install": True})


if __name__ == "__main__":
    unittest.main()
