import unittest
from kanto_runtime_projection import callback,section

class RuntimeProjection(unittest.TestCase):
    def test_only_typed_literal_signature_resolves(self):
        self.assertEqual(callback('BlueKantoPilot.league_advance("lorelei", 604, 2, 3)'),("league_advance",1,604))
        self.assertEqual(callback("BlueKantoPilot.league_route_gate(604, 1, 2, 3)"),("league_route_gate",0,604))
        for unknown in ("foo(604)","BlueKantoPilot.league_route_gate(game_map.id, 1, 2, 3)",
                        "BlueKantoPilot.league_route_gate(604, 1, 2, 3); foo(7)"):
            self.assertIsNone(callback(unknown))

    def test_pbs_section_version_is_not_a_map(self):
        self.assertEqual(section("[604,2]"),(604,",2"))
        self.assertEqual(section("[604_0]"),(604,"_0"))
        with self.assertRaises(ValueError): section("[604,2,1]")
