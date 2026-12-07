"""B08a Wyndon Station source-only upper landing, without service.

The guide documents a vending appliance on the *upper level* of Wyndon Station,
separate from the green storefront Poké Mart:
https://bulbapedia.bulbagarden.net/wiki/Wyndon#Wyndon_Station
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon/
No placement of automatic rails, platform, stairs/escalator, storefront
floor, or any other landmark without observation. These two idless fragments
are original Kanto geometry: a lower-facing approach and an upper landing
with a closed service frontage. The separation is not a real transition.
"""
from copy import deepcopy
import json
import unittest

import galar_b05e_ballonlea_stadium_shell as indoor
import galar_b06c_outer_spikemuth_sealed as coast
import galar_b06e_hotel_ionia_dry_shells as roles
import galar_b07a_spikemuth_dry_alley as street
import galar_b07b_white_hill_dry_station as white
import galar_b07c_spikemuth_piers_order as order
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import walk
from galar_postwick_pilot import check
from galar_route05 import read

LOW_SIZE, UPPER_SIZE = (36, 22), (35, 20)
LOW_FLOOR = rectangle(6, 11, 29, 18) | rectangle(16, 18, 20, 20) | rectangle(16, 6, 20, 12)
UP_FLOOR = rectangle(8, 7, 28, 13) | rectangle(6, 10, 10, 15) | rectangle(6, 14, 10, 17)
LOW_MARK = {"city_side": (18, 20), "level_change": (18, 6), "hall_center": (18, 14)}
UP_MARK = {"level_change": (8, 17), "landing": (8, 12), "upper_vending": (24, 7)}
LOW_CAPS = {"city_side": (18, 21), "level_change": (18, 5)}
UP_CAPS = {"level_change": (8, 18), "upper_vending": (24, 6)}
VENDING_TRIM = rectangle(22, 6, 26, 6) - {UP_CAPS["upper_vending"]}
LOW_TRIM = rectangle(17, 5, 19, 5) - {LOW_CAPS["level_change"]}


def grid(size, dry, trim):
    w, h = size
    return ["".join("." if (x, y) in dry else "T" if (x, y) in trim else "B"
                    for x in range(w)) for y in range(h)]


def layouts():
    return grid(LOW_SIZE, LOW_FLOOR, LOW_TRIM), grid(UPPER_SIZE, UP_FLOOR, VENDING_TRIM)


def reservations(reg, cat):
    white.reservations(reg, cat)
    keys = set(reg["maps"]) | {m["key"] for m in cat["maps"]}
    check(not any("galar" in k and "wyndon" in k and "station" in k for k in keys),
          "Wyndon Station and its landing fragments must not gain map IDs here")


def fragment(rows, size, markers, caps, floor, trim):
    model, dry, digest = street.render(rows, size, indoor.ROLE, 3)
    w, h = size
    check(all(model[p] == "B" for p in caps.values()) and
          all(role == "B" for (x, y), role in model.items() if x in (0, w-1) or y in (0, h-1)),
          "public-entry, level-change and vending thresholds must stay closed")
    check({p for p, r in model.items() if r == "T"} == trim,
          "inert station frontage furniture must stay intact")
    check(all(p not in dry and sum(abs(a-b) for a,b in zip(p, markers[k])) == 1 for k,p in caps.items()),
          "each capped point needs a dry local stance")
    k = next(k for k in caps if k != "level_change")
    start, goal = markers["level_change"], markers[k]
    there, back = walk(start, dry), walk(goal, dry)
    check(set(there) == dry == floor == set(back) and set(markers.values()) <= dry and
          there[goal] == back[start], "native dry fragment must not gain an unsourced annex")
    return {"dry": len(dry), "steps_each_way": there[goal], "hash": digest}


def compile_shell(lower, upper, proof, prior_street, prior_white, prior_order):
    roles.check_roles(proof)
    order.previous_is_sealed(prior_street, prior_white)
    check(prior_order["marker"] == "MAPID_GALAR_B07C_SPIKEMUTH_PIERS_ORDER_SOURCE_QA_OK" and
          not prior_order["gameplay"] and prior_order["geometry_links"] == prior_order["live_awards"] == 0,
          "previous story source receipt must remain inert")
    bottom = fragment(lower, LOW_SIZE, LOW_MARK, LOW_CAPS, LOW_FLOOR, LOW_TRIM)
    top = fragment(upper, UPPER_SIZE, UP_MARK, UP_CAPS, UP_FLOOR, VENDING_TRIM)
    check(bottom["hash"] != top["hash"] and prior_white["map_sha256"] not in (bottom["hash"], top["hash"]),
          "upper landing must be distinct from White Hill and from its lower fragment")
    return {"marker": "MAPID_GALAR_B08A_WYNDON_STATION_UPPER_LANDING_SOURCE_OK",
            "city_reference_id": 7010, "station_id": None, "lower_id": None, "upper_id": None,
            "size_lower": LOW_SIZE, "size_upper": UPPER_SIZE, "lower": bottom, "upper": top,
            "vending_frontage_upper_only": True, "sealed_entries": 4, "rail_platform_geometry": False,
            "storefront_floor_verified": False, "floor_linked": False, "train_service": False, "vending_service": False,
            "events": 0, "transfers": 0, "new_ids": 0, "installed": False, "native": False}


def prior():
    s = street.compile_layout(street.street(), street.room(), *street.evidence())
    return s, white.compile_shell(white.layout(), indoor.role_observation(), s), order.audit_trace(17, order.case())


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous = prior()
        cls.proof = indoor.role_observation()

    def compile(self, lo, up):
        return compile_shell(lo, up, self.proof, *self.previous)

    def test_idless_upper_landing_distinct_from_white_hill_and_inert(self):
        a = self.compile(*layouts())
        self.assertEqual(a, self.compile(*layouts()))
        self.assertNotEqual(a["lower"]["hash"], a["upper"]["hash"])
        self.assertEqual((a["new_ids"], a["transfers"], a["events"], a["sealed_entries"]), (0, 0, 0, 4))
        self.assertTrue(a["vending_frontage_upper_only"])
        self.assertFalse(a["floor_linked"] or a["vending_service"] or a["train_service"])

    def test_refuse_four_opening_points(self):
        for is_top, caps in ((False, LOW_CAPS), (True, UP_CAPS)):
            for p in caps.values():
                a = layouts()
                coast.change(a[is_top], p, ".")
                with self.subTest(upper=is_top, p=p), self.assertRaisesRegex(ValueError, "stay closed"):
                    self.compile(*a)

    def test_refuse_relocating_the_vending_frontage_to_the_lower_floor(self):
        lo, up = layouts()
        coast.change(lo, (15, 10), "T")
        with self.assertRaisesRegex(ValueError, "furniture"):
            self.compile(lo, up)

    def test_refuse_fabricated_upper_room_extension(self):
        lo, up = layouts()
        coast.change(up, (29, 9), ".")
        with self.assertRaisesRegex(ValueError, "unsourced annex"):
            self.compile(lo, up)

    def test_refuse_room_id_allocation(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:wyndon_station_upper"] = {"owner": "galar", "id": 7099, "state": "reserved"}
        with self.assertRaisesRegex(ValueError, "must not gain map IDs"):
            reservations(reg, cat)

    def test_all_prior_geometry_remains_exact(self):
        a, b, c = deepcopy(self.previous)
        b["map_sha256"] = a["room_sha"]
        with self.assertRaisesRegex(ValueError, "stay exactly sealed"):
            compile_shell(*layouts(), self.proof, a, b, c)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_shell(*layouts(), indoor.role_observation(), *prior()), sort_keys=True))
    unittest.main(verbosity=2)
