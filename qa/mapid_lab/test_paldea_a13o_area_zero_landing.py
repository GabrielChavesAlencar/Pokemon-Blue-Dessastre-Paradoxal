from dataclasses import replace
from itertools import permutations
import json
import unittest

import paldea_a13n_zero_gate_expedition as departure
import paldea_a13o_area_zero_landing as landing
import paldea_a13m_zero_gate_exterior as exterior
import test_paldea_a13n_zero_gate_expedition as upstream


def accepts(edition, facts, upstream_facts=None):
    return landing.source_foot_approach_only(upstream.opening(), edition,
                                             upstream.exact(edition) if upstream_facts is None else upstream_facts,
                                             facts)


class Landing(unittest.TestCase):
    def test_two_editions_one_order_each(self):
        for edition in departure.Edition:
            exact = landing.expected_landing(edition)
            self.assertEqual([row for row in permutations(exact) if accepts(edition, row)], [exact])

    def test_nemona_on_board_but_missing_then_rejoins(self):
        for edition in departure.Edition:
            exact = landing.expected_landing(edition)
            full = departure.GROUP
            self.assertEqual(exact[0].people, full)
            self.assertEqual(exact[1].people, full - {departure.Person.NEMONA})
            self.assertEqual(exact[2].people, full)
            self.assertEqual(exact[3].people, full)
            with_nemona_too_soon = replace(exact[1], people=full)
            self.assertFalse(accepts(edition, (exact[0], with_nemona_too_soon, *exact[2:])))
            for person in full:
                self.assertFalse(accepts(edition, (*exact[:2], replace(exact[2], people=full-{person}), exact[3])))

    def test_wrong_mount_and_wrong_radio_voice_fail(self):
        a, b = tuple(departure.Edition)
        first = landing.expected_landing(a)
        second = landing.expected_landing(b)
        self.assertFalse(accepts(a, (replace(first[0], carrier=second[0].carrier), *first[1:])))
        self.assertFalse(accepts(a, (first[0], replace(first[1], carrier=second[1].carrier), *first[2:])))
        self.assertFalse(accepts(a, (*first[:3], replace(first[3], voice=second[3].voice))))

    def test_briefing_not_an_unlock_or_station_proof(self):
        edition = departure.Edition.SCARLET
        exact = landing.expected_landing(edition)
        for fake_count in (None, False, 3, 5, 4.0, "4"):
            self.assertFalse(accepts(edition, (*exact[:3], replace(exact[-1], requested_locks=fake_count))))
        for other_place in (landing.Place.STATION, landing.Place.POSTGAME, landing.Place.SURFACE):
            self.assertFalse(accepts(edition, (*exact[:3], replace(exact[-1], target=other_place))))

    def test_requires_exact_previous_trace_not_a_phase_flag(self):
        a, b = tuple(departure.Edition)
        exact = landing.expected_landing(a)
        nonproof = departure.Record(upstream.opening(), a, departure.Phase.DEPARTURE_WITNESSED)
        for trace in ((), upstream.exact(a)[:-1], tuple(reversed(upstream.exact(a))),
                      upstream.exact(b), nonproof):
            self.assertFalse(accepts(a, exact, trace))
        self.assertFalse(landing.source_foot_approach_only(None, a, upstream.exact(a), exact))

    def test_incomplete_duplicate_and_wrong_observation_types(self):
        edition = departure.Edition.VIOLET
        exact = landing.expected_landing(edition)
        for i in range(len(exact)):
            self.assertFalse(accepts(edition, exact[:i]+exact[i+1:]))
        self.assertFalse(accepts(edition, (*exact, exact[-1])))
        self.assertFalse(accepts(edition, list(exact)))
        self.assertFalse(accepts(edition, (replace(exact[0], people=set(departure.GROUP)), *exact[1:])))

    def test_exterior_and_caps_unchanged(self):
        data = exterior.proof()
        self.assertEqual(data["geometry_sha256"], upstream.EXTERIOR_SHA)
        self.assertEqual(data["sealed_caps"], 2)
        self.assertFalse(data["story_or_descent_enabled"])


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Landing))
    if not result.wasSuccessful() or result.testsRun != 7:
        raise SystemExit(1)
    print("PALDEA_A13O_AREA_ZERO_LANDING_SOURCE_OK "+json.dumps(
        {"canonical_traces":2,"landing_permutations":48,"temporarily_absent":"nemona",
         "joined_for_biometrics":4,"station_locks_required":4,"station_locks_changed":0,
         "ride_activated":False,"landed_in_runtime":False,"assets_imported":0,"map_ids":0,"actors_installed":0},
        sort_keys=True))
