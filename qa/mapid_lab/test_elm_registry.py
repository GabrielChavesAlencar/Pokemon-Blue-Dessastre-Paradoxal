"""Protect the already packaged Elm lab from the allocator in the extended profile."""
from copy import deepcopy
from pathlib import Path
import unittest

from registry import RegistryError, audit_transition, parse, reserve

REGISTRY = Path(__file__).with_name("extended_registry.json")
ELM = "johto:elm_laboratory"

class ElmRegistryContract(unittest.TestCase):
    def setUp(self):
        self.state = parse(REGISTRY.read_bytes())

    def test_protect_exact_recipe_identity(self):
        row = self.state["maps"][ELM]
        self.assertEqual((row["owner"], row["id"], row["state"]), ("johto", 1074, "reserved"))
        self.assertEqual(reserve(self.state, ELM, "test:by-canonical-key"), 1074)

    def test_next_johto_request_skips_elm_without_mutating_prior_records(self):
        prior = deepcopy(self.state)
        self.assertGreaterEqual(reserve(self.state, "johto:qa_new_candidate", "test:disposable"), 1075)
        audit_transition(prior, self.state)
        self.assertEqual(self.state["maps"][ELM], prior["maps"][ELM])

    def test_baseline_terrain_and_elm_are_distinct(self):
        actual = {row["id"] for key,row in self.state["maps"].items()
                  if key != ELM and row["owner"] == "johto" and row["id"] < 1074}
        self.assertEqual(actual, set(range(1000,1074)))

    def test_duplicate_and_removal_are_refused(self):
        forged = deepcopy(self.state)
        forged["maps"]["johto:wrong_owner"] = deepcopy(forged["maps"][ELM])
        with self.assertRaisesRegex(RegistryError, "duplicate MapID 1074"):
            audit_transition(self.state, forged)
        del forged["maps"]["johto:wrong_owner"]
        del forged["maps"][ELM]
        with self.assertRaisesRegex(RegistryError, "deleted or renumbered"):
            audit_transition(self.state, forged)

if __name__ == "__main__":
    unittest.main()
