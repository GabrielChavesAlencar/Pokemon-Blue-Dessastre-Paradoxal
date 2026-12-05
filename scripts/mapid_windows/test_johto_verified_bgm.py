"""Verify scoped bindings and no implicit replacement, with no donor bytes."""
import unittest
from unittest.mock import patch

from scripts.mapid_windows import johto_verified_bgm as bgm
from server.ruby_marshal import RubyObject


class JohtoBGM(unittest.TestCase):
    def setUp(self):
        self.index = {1039: RubyObject("RPG::MapInfo", {"@name": b"BlueLab_johto_Route 38"})}
        self.catalog = {"maps": [{"source_id": 118, "id": 1039, "title": "Route 38"}]}
        self.cue = RubyObject("RPG::AudioFile", {"@name": b""})
        self.world = RubyObject("RPG::Map", {"@autoplay_bgm": False, "@bgm": self.cue})

    def test_real_region_id_and_absence_of_native_cue_are_required(self):
        self.assertTrue(bgm.eligible(1039, self.catalog, self.index, self.world))
        self.cue.attrs["@name"] = b"Author preference"
        self.assertFalse(bgm.eligible(1039, self.catalog, self.index, self.world))
        self.index[1039].attrs["@name"] = b"Different map"
        with self.assertRaises(ValueError):
            bgm.eligible(1039, self.catalog, self.index, self.world)

    def test_elm_append_has_exact_parent_and_title(self):
        self.index[1074] = RubyObject("RPG::MapInfo", {"@name": b"BlueLab_johto_Elm Laboratory", "@parent_id": 1002})
        self.assertTrue(bgm.eligible(1074, self.catalog, self.index, self.world))
        self.index[1074].attrs["@parent_id"] = 1003
        with self.assertRaises(ValueError):
            bgm.eligible(1074, self.catalog, self.index, self.world)

    def test_map_scope_and_provenance_are_explicit(self):
        self.assertEqual(set(bgm.MAPS), {1002, 1003, 1026, 1039, 1040, 1074})
        self.assertEqual({row[2] for row in bgm.MAPS.values()}, set(bgm.TRACKS))
        self.assertEqual(bgm.MAPS[1002], (79, "New Bark Town", "HGSS 104 New Bark Town"))
        self.assertEqual(bgm.MAPS[1026], (104, "Route 29", "HGSS 109 Route 29"))
        self.assertFalse(bgm.TRACKS[bgm.ROUTE38][-1])

    def test_only_the_exact_origin_and_pin_can_activate(self):
        name = "HGSS 104 New Bark Town"
        row = bgm.TRACKS[name]
        self.assertFalse(bgm.matches(b"", row))
        self.assertFalse(bgm.matches(b"OggS" + bytes(row[0] - 4), row))
        with patch.object(bgm, "build_opener") as opener:
            self.assertIsNone(bgm.retrieve(bgm.ROUTE38, bgm.TRACKS[bgm.ROUTE38]))
            opener.assert_not_called()
            opener.side_effect = TimeoutError
            self.assertIsNone(bgm.retrieve(name, row))


if __name__ == "__main__":
    unittest.main()
