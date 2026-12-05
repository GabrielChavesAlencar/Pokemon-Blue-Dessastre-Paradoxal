"""Enforce the A06b reference-only boundary; no I/O beyond static QA fixtures."""
import json
import re
import unittest

import paldea_cortondo as town

CLAIM_WORDS = ("olivao", "oliveroll", "oliverollchallenge", "oliverollfield",
               "oliveorchard", "olivecourt", "olivefield", "olivechallenge")


def normalized(label):
    return re.sub(r"[^a-z]", "", label.casefold().replace("ã", "a"))


def check(reg, catalog, ends):
    town.own(reg, catalog)
    if ends["northwest_olive_roll"] != ((11, 1), (11, 0), None):
        raise ValueError("A06b requires original closed Cortondo shoulder without destination")
    if ends["west_orchard"] != ((1, 15), (0, 15), None):
        raise ValueError("A06b cannot identify the western orchard as the Olive Roll field")
    for key, name in [*((k, r.get("name", "")) for k, r in reg["maps"].items()
                       if r.get("owner") == "paldea"),
                      *((r["key"], r["name"]) for r in catalog["maps"])]:
        slug, display = normalized(key.rsplit(":", 1)[-1]), normalized(name)
        if any(word in slug or word in display for word in CLAIM_WORDS):
            raise ValueError("A06b cannot bind an independent Olive Roll/Orchard MapID")


class OliveRollReference(unittest.TestCase):
    def setUp(self):
        get = lambda name: json.loads((town.cabo.HERE / name).read_text(encoding="utf-8"))
        self.reg = get("extended_registry.json")
        self.catalog = get("paldea_lab_candidate.json")
        self.ends = dict(town.ENDS)

    def test_current_reservations_and_caps(self):
        check(self.reg, self.catalog, self.ends)

    def test_reject_using_an_existing_route_as_destination(self):
        self.ends["northwest_olive_roll"] = ((11, 1), (11, 0), town.area.KEY)
        with self.assertRaisesRegex(ValueError, "closed Cortondo shoulder"):
            check(self.reg, self.catalog, self.ends)

    def test_reject_claim_in_catalog(self):
        self.catalog["maps"].append({"key": "paldea:sv:olive_roll",
                                     "name": "Olive Roll", "id": 8999,
                                     "state": "reference_only"})
        with self.assertRaisesRegex(ValueError, "independent Olive Roll/Orchard MapID"):
            check(self.reg, self.catalog, self.ends)

    def test_reject_west_orchard_substitution(self):
        self.ends["west_orchard"], self.ends["northwest_olive_roll"] = (
            self.ends["northwest_olive_roll"], self.ends["west_orchard"])
        with self.assertRaisesRegex(ValueError, "closed Cortondo shoulder"):
            check(self.reg, self.catalog, self.ends)


if __name__ == "__main__":
    unittest.main()
