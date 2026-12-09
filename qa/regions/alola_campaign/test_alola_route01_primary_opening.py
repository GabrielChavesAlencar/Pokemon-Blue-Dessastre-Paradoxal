"""The bundle recipe dispatches only owned map/event composers."""
import unittest
from unittest.mock import Mock, patch

import alola_route01_primary_opening as opening


class OpeningTest(unittest.TestCase):
    def test_opening_rejects_partial_dependencies(self):
        for kwargs in ({"mahalo": ("trail", "floor", "tread")}, {"lillie": True},
                       {"native_rescue": True}, {"hala_report": True}):
            with self.subTest(kwargs=kwargs), patch.object(opening, "wire_home") as home:
                with self.assertRaises(ValueError):
                    opening.compose_opening("home", "route", "sheet", {}, **kwargs)
                home.assert_not_called()

    def test_complete_bundle_connects_only_the_four_existing_maps(self):
        registry = object()
        town_floor, trail_floor, tread = object(), object(), object()
        dispatch = Mock()
        results = {
            "wire_home": {6010: "door", 6027: "house"},
            "wire_starter": "starter",
            "wire_hau": "hau",
            "wire_iki": {6010: "route-iki", 6000: "south-iki"},
            "wire_mahalo": {6000: "both-iki-ports", 6028: "trail-entrance"},
            "wire_hala": "iki-report",
            "wire_lillie": "lillie",
            "wire_rescue": "rescue",
        }
        for name, result in results.items():
            getattr(dispatch, name).return_value = result
        with patch.multiple(opening, **{name: getattr(dispatch, name) for name in results}):
            actual = opening.compose_opening(
                "home", "route", "sheet", registry, iki=("town", town_floor),
                mahalo=("trail", trail_floor, tread), lillie=True,
                native_rescue=True, hala_report=True)
        self.assertEqual(actual, {6000: "iki-report", 6010: "route-iki",
                                  6027: "house", 6028: "rescue"})
        dispatch.wire_iki.assert_called_once_with("hau", "town", "sheet", town_floor, registry)
        dispatch.wire_mahalo.assert_called_once_with("south-iki", "trail", town_floor, trail_floor, registry)
        dispatch.wire_hala.assert_called_once_with("both-iki-ports", town_floor)
        dispatch.wire_lillie.assert_called_once_with("trail-entrance", tread, registry)
        dispatch.wire_rescue.assert_called_once_with("lillie", trail_floor, native=True)
