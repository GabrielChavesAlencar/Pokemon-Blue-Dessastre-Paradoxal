"""Source-only tests of the next Johto field BGM rows, with no audio bytes."""
import json
import unittest

from scripts.mapid_windows import johto_verified_bgm_next as bgm
from server.ruby_marshal import RubyObject


class NextJohtoBGM(unittest.TestCase):
    def setUp(self):
        raw = (bgm.ROOT / bgm.MANIFEST_PATH).read_bytes()
        self.raw = raw
        self.rows, self.active, self.pins = bgm.read_plan(raw)
        self.catalog = json.loads((bgm.ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_bytes())
        self.index = {mid: RubyObject("RPG::MapInfo", {"@name": "BlueLab_johto_" + self.rows[mid]["title"]})
                      for mid in self.active}
        self.cue = RubyObject("RPG::AudioFile", {"@name": b""})
        self.world = RubyObject("RPG::Map", {"@autoplay_bgm": False, "@bgm": self.cue})
        self.worlds = lambda mid: self.world

    def plan(self):
        return bgm.validated_cues(self.catalog, self.index, self.worlds, self.rows, self.active)

    def test_counts_and_dispositions(self):
        result = self.plan()
        self.assertEqual(len(result), 41)
        self.assertEqual(len(set(result.values())), 15)
        self.assertFalse(set(result) & bgm.FIRST.keys())
        self.assertEqual(self.rows[1025]["sequence"], "SEQ_SILENCE_FIELD")
        self.assertNotIn(1025, result)
        self.assertNotIn(1047, result)

    def test_dark_cave_and_prior_variant_are_explicit(self):
        result = self.plan()
        self.assertEqual(result[1029], "HGSS 179 Ice Path")
        self.assertEqual(result[1060], "HGSS 179 Ice Path")
        self.assertEqual(result[1032], "HGSS 128 Union Cave")
        self.assertEqual(result[1030], "HGSS 120 Route 30")
        self.assertEqual(self.rows[1030]["basis"], "prior_blue_theme_variant")
        self.assertNotIn(1035, result)

    def test_native_cue_never_overwritten(self):
        self.world.attrs["@autoplay_bgm"] = True
        self.assertFalse(self.plan())
        self.world.attrs["@autoplay_bgm"] = False
        self.cue.attrs["@name"] = b"native cue plus preference"
        self.assertFalse(self.plan())

    def test_mutated_manifest_or_map_identity_is_refused(self):
        with self.assertRaises(ValueError):
            bgm.read_plan(self.raw + b" ")
        self.index[1029].attrs["@name"] = "other map"
        with self.assertRaises(ValueError):
            self.plan()


if __name__ == "__main__":
    unittest.main()
