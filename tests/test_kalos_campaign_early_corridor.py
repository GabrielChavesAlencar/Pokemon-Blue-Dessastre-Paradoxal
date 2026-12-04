from copy import deepcopy
import unittest

from qa.kalos_campaign import audit_early_corridor as p

class DirectedCorridor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edges = p.source_doors(p.opening_layouts(river_services=True))

    def test_generated_rules_and_sequences(self):
        p.assert_compiler_wiring()
        result = p.audit(self.edges)
        self.assertEqual(result["maps"], 23)
        self.assertEqual(result["transfer_records"], 44)
        self.assertEqual(result["gate_state_combinations"], 32)
        self.assertEqual(result["forward_deny_checks"], 160)
        self.assertEqual(result["optional_service_dead_ends"], 2)
        self.assertGreater(result["return_checks"], 0)

    def test_opened_untested_forward_bridge_cannot_count(self):
        edited = self.edges | {p.bridge.BRIDGE: None}
        with self.assertRaisesRegex(ValueError, "Gate bypass.*snorlax"):
            p.audit(edited)

    def test_lost_reverse_route_blocks_audit(self):
        edited = self.edges.copy()
        del edited[("R07_LESTE", "CAMPHRIER")]
        with self.assertRaisesRegex(ValueError, "No guaranteed return"):
            p.audit(edited)

    def test_optional_service_cannot_be_used_as_a_bridge_shortcut(self):
        edited = self.edges | {("R07_LESTE", "CRECHE_R07"): None}
        with self.assertRaisesRegex(ValueError, "Optional service bypasses"):
            p.audit(edited)

    def test_unreviewed_house_or_missing_port_blocks_source(self):
        base = p.opening_layouts(river_services=True)
        other = deepcopy(base)
        other["IRRELEVANT_HOUSE"] = other["TERREO"]
        with self.assertRaisesRegex(ValueError, "unapproved interior"):
            p.source_doors(other)
        del base["R01"]["links"]["AQUACORDE"]
        with self.assertRaisesRegex(ValueError, "Missing reciprocal"):
            p.source_doors(base)

if __name__ == "__main__":
    unittest.main()
