"""Fixture checks for inert native TerrainTag definitions and cave layer triage."""
from pathlib import Path
import sys
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
from johto_j19_terrain_semantics import Tag, _cell_reason, _registry, engine_terrain_tags


def entry(text):
    return [1, b"TerrainTag", zlib.compress(text.encode())]


DEFINITIONS = """
GameData::TerrainTag.register({
  :id => :None,
  :id_number => 0
})
GameData::TerrainTag.register({
  :id => :Ice,
  :id_number => 12,
  :ice => true,
  :must_walk_or_run => true
})
"""


class JohtoTerrainSemanticsTests(unittest.TestCase):
    def test_reads_literals_without_evaluating_script(self):
        section, tags = _registry([entry(DEFINITIONS + '\nraise "must not run"')])
        self.assertEqual(section, "TerrainTag")
        self.assertEqual(tags[12], Tag(12, "Ice", frozenset({"ice", "must_walk_or_run"})))

    def test_duplicate_and_dynamic_registrations_and_wrong_binary_refused(self):
        for invalid in (DEFINITIONS + 'TerrainTag.register(anything)',
                        DEFINITIONS + DEFINITIONS,
                        DEFINITIONS.replace(":ice => true", ":ice => get_ice()")):
            with self.subTest(invalid=invalid[-30:]):
                with self.assertRaises(ValueError):
                    _registry([entry(invalid)])
        with self.assertRaisesRegex(ValueError, "length"):
            engine_terrain_tags(b'not the engine')

    def test_priority_and_special_controller_reasons_are_distinct(self):
        tags = {0: Tag(0, "None", frozenset()), 12: Tag(12, "Ice", frozenset({"ice"})),
                6: Tag(6, "StillWater", frozenset({"can_surf"}))}
        self.assertEqual(_cell_reason([], tags), ["no_base_tile"])
        ice = [{"layer": 0, "tag": 12, "priority": 0, "mask": 0}]
        self.assertEqual(_cell_reason(ice, tags), ["controller_ice"])
        water = [{"layer": 0, "tag": 6, "priority": 0, "mask": 15}]
        self.assertEqual(_cell_reason(water, tags), ["controller_can_surf", "no_direction_open_under_conservative_mask"])
        unknown = [{"layer": 0, "tag": 0, "priority": 0, "mask": 2},
                   {"layer": 1, "tag": 42, "priority": 2, "mask": 1}]
        self.assertEqual(_cell_reason(unknown, tags), ["directionally_restricted", "priority_overlay", "unknown_tag"])


if __name__ == "__main__":
    unittest.main()
