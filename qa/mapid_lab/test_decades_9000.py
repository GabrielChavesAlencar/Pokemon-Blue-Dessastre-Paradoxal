"""Negative checks for the Decades reference preflight."""
import json
import unittest

from decades_9000 import LEGACY_TRANSFERS, PINS, audit_transfers, projection_for
from registry import RegistryError


class DecadesProjectionTests(unittest.TestCase):
    def setUp(self):
        self.source = json.loads(PINS.read_text(encoding="utf-8"))

    def test_refuses_an_occupied_target(self):
        with self.assertRaisesRegex(RegistryError, "collides"):
            projection_for(self.source, {9077})

    def test_refuses_a_new_owner_for_the_historical_transfer(self):
        project = projection_for(self.source, set())
        location, coordinates = next(iter(LEGACY_TRANSFERS.items()))
        with self.assertRaisesRegex(RegistryError, "gained an owner"):
            audit_transfers([(location, {"@code": 201, "@parameters": coordinates})],
                            project, self.source["revision"], {3})

    def test_refuses_a_new_reference_to_a_missing_map(self):
        project = projection_for(self.source, set())
        with self.assertRaisesRegex(RegistryError, "unresolved source map"):
            audit_transfers([((32, 3, 1, 0), {"@code": 201, "@parameters": [0, 3, 25, 6, 2, 0]})],
                            project, self.source["revision"], set())


if __name__ == "__main__":
    unittest.main()
