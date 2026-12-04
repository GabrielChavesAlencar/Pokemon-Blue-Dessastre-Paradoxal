import unittest

from un02_route2_draft import (CITY_THRESHOLD,NORTH_CLOSED_EDGE,ROCK,SOUTH_LANDING,at,
                              inspect_draft,opening,proposed_city_only,route_drawing,verify_drawing)

class Route2AuthorDraftTest(unittest.TestCase):
    def test_draft_keeps_reference_and_has_no_events(self):
        r,_,_=inspect_draft()
        self.assertEqual(r["target_reference"],4047)
        self.assertEqual(r["draft_events"],0)
        self.assertFalse(r["map_id_bound"])
        self.assertFalse(r["route_2_mounted"])
        self.assertTrue(r["striaton_north_edge_closed"])

    def test_landing_softlock_is_rejected(self):
        route=route_drawing()
        at(route,1,*SOUTH_LANDING,ROCK)
        with self.assertRaisesRegex(ValueError,"softlock"):
            verify_drawing(route,proposed_city_only(),opening.accumula())

    def test_unverified_north_exit_is_rejected(self):
        route=route_drawing()
        at(route,1,*NORTH_CLOSED_EDGE,0)
        with self.assertRaisesRegex(ValueError,"closed edge"):
            verify_drawing(route,proposed_city_only(),opening.accumula())

    def test_city_threshold_cannot_be_added_to_baseline(self):
        original=opening.accumula()
        at(original,1,*CITY_THRESHOLD,0)
        with self.assertRaisesRegex(ValueError,"closed edge"):
            verify_drawing(route_drawing(),proposed_city_only(),original)
