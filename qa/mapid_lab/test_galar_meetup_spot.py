from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_meetup_spot import (
    GAP, HERE, MARKS, MID, PERIMETER_TILES, SEALED, actual_passage, geometry,
    validate_ids, wrap_map,
)


def read(name):
    return json.loads((HERE/name).read_bytes())


class MeetupSpot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read("galar_meetup_spot_layout.json")
        cls.registry = read("extended_registry.json")
        cls.candidate = read("galar_lab_candidate.json")
        cls.roles = read("galar_route02_source_roles.json")["roles"]

    def palette(self, cells):
        # Only reuse numeric roles already witnessed against the exact Kanto atlas.
        used = (set(cells)-{0}) | PERIMETER_TILES
        self.assertLessEqual(used, set(map(int,self.roles)))
        p,t = ([0]*(max(used)+1) for _ in range(2))
        for n in used:
            p[n],_,t[n] = self.roles[str(n)]
        return p,t

    def edit_tile(self, x, y, glyph):
        doc = deepcopy(self.doc)
        row = doc["rows"][y]
        doc["rows"][y] = row[:x]+glyph+row[x+1:]
        return doc

    def test_exclusive_existing_ids(self):
        validate_ids(self.registry,self.candidate)
        for mid in (MID,7039):
            bad = deepcopy(self.registry)
            bad["maps"]["unexpected"] = {"id":mid, "owner":"other", "state":"reserved"}
            with self.assertRaisesRegex(ValueError,"ambiguous reserved Galar identity"):
                validate_ids(bad,self.candidate)

    def test_exact_reviewed_roles_and_serialization(self):
        cells,by = geometry(self.doc)
        p,t = self.palette(cells)
        dry = actual_passage(cells,by,p,t)
        self.assertEqual(len(dry), 455)
        self.assertEqual(len(by["F"]), 91)
        self.assertEqual(len(by["S"]), 45)
        self.assertLessEqual({tuple(v) for v in MARKS.values()},dry)
        self.assertFalse(dry & {tuple(v) for v in SEALED.values()})
        self.assertEqual(sha256(wrap_map(cells,1)).hexdigest(),
                         "1b099a264740cc3d64e5f89c81c45a84446b39d7a2350b6c7b98b34ab14042e5")

    def test_all_five_caps_stay_closed(self):
        for x in GAP:
            with self.subTest(x=x), self.assertRaisesRegex(ValueError,"sealed"):
                geometry(self.edit_tile(x,0,"P"))

    def test_station_never_becomes_a_door(self):
        with self.assertRaisesRegex(ValueError,"sealed station door"):
            geometry(self.edit_tile(*SEALED["station_door"],"Q"))

    def test_fence_does_not_allow_a_bypass(self):
        with self.assertRaisesRegex(ValueError,"one five-wide opening"):
            geometry(self.edit_tile(20,4,"P"))

    def test_no_encounter_terrain_glyph_or_tag(self):
        with self.assertRaisesRegex(ValueError,"unsupported encounter"):
            geometry(self.edit_tile(*MARKS["meeting_plaza"],"G"))
        cells,by = geometry(self.doc)
        p,t = self.palette(cells)
        t[401] = 2
        with self.assertRaisesRegex(ValueError,"encounter tag"):
            actual_passage(cells,by,p,t)

    def test_reject_removed_solid_door_mask(self):
        cells,by = geometry(self.doc)
        p,t = self.palette(cells)
        p[808] = 0
        with self.assertRaisesRegex(ValueError,"wrong Kanto passage"):
            actual_passage(cells,by,p,t)


if __name__ == "__main__":
    unittest.main(verbosity=2)
