"""Unit contracts for the pinned Hoenn field-audio recipe (no donor bytes)."""
from hashlib import sha1
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.mapid_windows.hoenn_verified_bgm import acquire, alias_for, render, track_for
from server.ruby_marshal import RubyObject

ROUTE = "Audio/BGM/ORAS Route 101 (Route 101).ogg"
SAMPLE = b"OggS" + b"fixture"
ROW = {"type": "blob", "size": len(SAMPLE),
       "sha": sha1(b"blob " + str(len(SAMPLE)).encode() + b"\0" + SAMPLE).hexdigest()}
SOURCE = (Path(__file__).with_name("RegionalStartRuntime.rb")).read_text(encoding="utf-8")


class VerifiedBGM(unittest.TestCase):
    def test_explicit_authored_allowlisted_cue_only(self):
        bgm = RubyObject("RPG::AudioFile", {"@name": ROUTE[10:-4].encode(), "@volume": 73, "@pitch": 100})
        world = RubyObject("RPG::Map", {"@autoplay_bgm": True, "@bgm": bgm})
        self.assertEqual(track_for(world, {ROUTE: ROW}), (ROUTE, 73))
        self.assertIsNone(track_for(world, {}))
        world.attrs["@autoplay_bgm"] = False
        self.assertIsNone(track_for(world, {ROUTE: ROW}))
        world.attrs["@autoplay_bgm"] = True
        bgm.attrs["@name"] = b"../../outside"
        self.assertIsNone(track_for(world, {"Audio/BGM/../../outside.ogg": ROW}))

    def test_adapter_preserves_legacy_controls_and_adds_exact_map(self):
        self.assertEqual(render(SOURCE, {}), SOURCE)
        alias = alias_for(ROUTE, ROW)
        output = render(SOURCE, {2001: (alias, 73)})
        self.assertIn(f'2001=>["{alias}",73].freeze', output)
        self.assertIn('!entry("map",game_map.map_id)', output)
        self.assertIn('!map.autoplay_bgm', output)
        with self.assertRaises(ValueError):
            render(SOURCE, {1008: (alias, 73)})

    def test_reuse_verified_bytes_without_network_or_overwrite(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            stock = root / ROUTE
            stock.parent.mkdir(parents=True)
            stock.write_bytes(SAMPLE)
            alias = alias_for(ROUTE, ROW)
            target = stock.with_name(alias + ".ogg")
            with patch("scripts.mapid_windows.hoenn_verified_bgm.urlopen") as network:
                self.assertEqual(acquire("unused", ROUTE, ROW, root), alias)
                self.assertEqual(acquire("unused", ROUTE, ROW, root), alias)
                self.assertEqual(target.read_bytes(), SAMPLE)
                target.write_bytes(b"existing unrelated track")
                self.assertIsNone(acquire("unused", ROUTE, ROW, root))
                self.assertEqual(target.read_bytes(), b"existing unrelated track")
                network.assert_not_called()


if __name__ == "__main__":
    unittest.main()
