"""Treat A07b as provenance only. No 8021 generation or travel entrypoint."""
from copy import deepcopy
import json
import unittest

import paldea_artazon as city


IDS = {"artazon": ("paldea:sv:artazon", 8004),
       "area_one": ("paldea:sv:province_10", 8021),
       "area_two": ("paldea:sv:province_11", 8022),
       "levincia": ("paldea:sv:levincia", 8005)}
ROUTES = {"artazon-east-center_to_area-one-center": ("dirt_road", "north_from_area_one_approach", "reference_only"),
          "area-one-road_to_area-two": ("schedar_controlled_road", "north", "closed"),
          "area-one-coast_to_area-two": ("eastern_shallows", "north_along_coast", "closed"),
          "area-two_to_levincia": ("south_city_approach", "toward_levincia_south", "reference_only")}


def check(plan, records, catalog, artazon_ends):
    city.cabo.need(plan["status"] == "reference_only", "8021 has no terrain proof")
    owned = city.cabo.validate(records)
    city.cabo.need(catalog["owner"] == "paldea", "wrong 8021 catalog owner")
    city.cabo.need(plan["ids"] == {label: mid for label, (_key, mid) in IDS.items()},
                   "Paldea reserved IDs changed")
    for key, mid in IDS.values():
        candidates = [r for r in catalog["maps"] if r["id"] == mid or r["key"] == key]
        city.cabo.need(owned.get(mid) == key and records["maps"][key]["state"] == "reserved"
                       and records["maps"][key]["evidence"] == city.cabo.PLAN
                       and len(candidates) == 1 and (candidates[0]["key"], candidates[0]["id"],
                       candidates[0]["state"]) == (key, mid, "reference_only"), "new route map binding")
    city.cabo.need(artazon_ends == {"south_province_three_west": ((1, 25), (0, 25), city.area.KEY)},
                   "invented Artazon eastern exit")
    city.cabo.need(set(plan["routes"]) == set(ROUTES), "new bypass or lost authentic route")
    for label, expected in ROUTES.items():
        r = plan["routes"][label]
        city.cabo.need(r["endpoints"] is None and (r["kind"], r["direction"], r["status"]) == expected,
                       f"route opened or geometry guessed: {label}")


class EastOneRouteEvidence(unittest.TestCase):
    def setUp(self):
        get = lambda p: json.loads((city.cabo.HERE / p).read_text(encoding="utf-8"))
        self.plan = get("paldea_a07b_east_one_reference.json")
        self.reg = get("extended_registry.json")
        self.catalog = get("paldea_lab_candidate.json")
        self.ends = dict(city.ENDS)

    def assert_scope(self):
        check(self.plan, self.reg, self.catalog, self.ends)

    def test_current_8021_remains_reference_only(self):
        self.assert_scope()

    def test_do_not_fake_dry_bypass_or_open_schedar(self):
        for route, replacement in (("area-one-coast_to_area-two", "dry_footpath"),
                                   ("area-one-road_to_area-two", "ordinary_bridge")):
            with self.subTest(route=route):
                plan = deepcopy(self.plan)
                plan["routes"][route]["kind"] = replacement
                with self.assertRaisesRegex(ValueError, "opened or geometry guessed"):
                    check(plan, self.reg, self.catalog, self.ends)

    def test_reject_binding_unproved_approach(self):
        self.plan["routes"]["artazon-east-center_to_area-one-center"]["endpoints"] = [[58, 22], [1, 27]]
        with self.assertRaisesRegex(ValueError, "geometry guessed"):
            self.assert_scope()

    def test_reject_new_artazon_exit_even_if_fixed_id_exists(self):
        self.ends["east_area_one"] = ((58,22),(59,22),"paldea:sv:province_10")
        with self.assertRaisesRegex(ValueError, "invented Artazon eastern exit"):
            self.assert_scope()

    def test_reject_marking_reserved_as_ready(self):
        next(row for row in self.catalog["maps"] if row["id"] == 8021)["state"] = "occupied"
        with self.assertRaisesRegex(ValueError, "new route map binding"):
            self.assert_scope()


if __name__ == "__main__":
    unittest.main()
