import unittest

import un02_prologue_preflight as a


class ProloguePreflight(unittest.TestCase):
    def test_existing_pilot_terrain_is_not_a_native_event_receipt(self):
        report = a.inspect_prologue()
        self.assertEqual(len(report["events"]), 13)
        self.assertEqual(len(report["paths_only_in_memory"]), 6)
        self.assertEqual(report["events"]["VISIT_BIANCA_HOME"]["status"], "UNRESOLVED_HOME")
        self.assertEqual(report["events"]["ROUTE2_PASSAGE"]["status"], "UN03_ROUTE_02_REFERENCE_ONLY")
        self.assertEqual(report["native_events_added"], 0)
        self.assertEqual(report["new_playable_phases"], 0)
        self.assertFalse(report["can_install"])

    def test_preflight_rejects_missing_return(self):
        _, events = a.load_project(a.ROOT)
        edges = set(a.PILOT_EDGES)
        with self.assertRaisesRegex(ValueError, "round-trip"):
            a.reconcile_targets(events, {}, edges)
