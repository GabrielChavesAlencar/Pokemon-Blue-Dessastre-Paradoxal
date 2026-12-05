"""Verify the detached Route 38 binding without distributing source recordings."""
import unittest

from scripts.mapid_windows import johto_verified_bgm as bgm
from server.ruby_marshal import RubyObject


class JohtoBGM(unittest.TestCase):
    def setUp(self):
        self.index = {1039: RubyObject("RPG::MapInfo", {"@name": b"BlueLab_johto_Route 38"})}
        self.catalog = {"maps": [{"source_id": 118, "id": 1039, "title": "Route 38"}]}
        self.cue = RubyObject("RPG::AudioFile", {"@name": b""})
        self.world = RubyObject("RPG::Map", {"@autoplay_bgm": False, "@bgm": self.cue})

    def test_real_region_id_and_absence_of_native_cue_are_required(self):
        self.assertTrue(bgm.check_identity(self.catalog, self.index, self.world))
        self.cue.attrs["@name"] = b"Author preference"
        self.assertFalse(bgm.check_identity(self.catalog, self.index, self.world))
        self.index[1039].attrs["@name"] = b"Different map"
        with self.assertRaises(ValueError):
            bgm.check_identity(self.catalog, self.index, self.world)

    def test_staged_render_scoped_to_real_route_preserves_prior_rules(self):
        src = (bgm.ROOT / "scripts/mapid_windows/RegionalStartRuntime.rb").read_text(encoding="utf-8")
        self.assertEqual(bgm.render(src, None), src)
        rendered = bgm.render(src, (bgm.MAP_ID, bgm.TRACK))
        self.assertIn('1039=>["HGSS 166 Route 38",100].freeze', rendered)
        self.assertIn('1002=>["HGSS 104 New Bark Town",85].freeze', rendered)
        self.assertIn("!map.autoplay_bgm", rendered)
        self.assertIn('!entry("map",game_map.map_id)', rendered)
        with self.assertRaises(ValueError):
            bgm.render(rendered, (bgm.MAP_ID, bgm.TRACK))

    def test_mismatched_or_missing_bytes_do_not_activate(self):
        self.assertFalse(bgm.verified_track(b""))
        self.assertFalse(bgm.verified_track(b"OggS" + bytes(bgm.AUDIO_SIZE - 4)))


if __name__ == "__main__":
    unittest.main()
