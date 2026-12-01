import os
from pathlib import Path
import shutil
import unittest
import zlib

from qa.unified_campaign import windows_ruby_reference_scan as refs
from qa.unified_campaign.johto_mapping import RemapBlocked


class RubyLexTest(unittest.TestCase):
    def test_deflate_is_bounded_and_rejects_a_suffix(self):
        message=b"$game_temp.player_new_map_id = 604"
        packed=zlib.compress(message)
        self.assertEqual(refs.inflate(packed,"fixture"),message.decode())
        for bad in (packed+b"x",packed[:-1],b"plain"):
            with self.subTest(bad=bad),self.assertRaises(RemapBlocked):
                refs.inflate(bad,"fixture")

    def test_archive_shapes_separate_compiled_plugins(self):
        self.assertEqual(list(refs.members([[123,b"Name",b"payload"]],plugins=False)),
                         [("section0",b"payload")])
        self.assertEqual(list(refs.members([[b"Plugin",{},[[b"abc.rb",b"payload"]]]],plugins=True)),
                         [("section0/source0",b"payload")])
        with self.assertRaises(RemapBlocked):
            list(refs.members([[b"Plugin",{},[[b"payload"]]]],plugins=True))

    def test_lexer_does_not_evaluate_and_ignores_comments_and_strings(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ripper runtime not present; helper also tested against pinned sources")
        data=refs.lex(['# $game_temp.player_new_map_id = 600\n'
                       '"pbWarpToMap(999,0,0)"\n'
                       'raise "this source must not execute"\n'
                       '$game_temp.player_new_map_id = 604\n'
                       'pbWarpToMap(609,1,2)\n'
                       'pbWarpToMap(map_id,1,2)\n'
                       '$game_map.map_id == 621\n'
                       '$game_temp.player_new_map_id = 30+70\n'],ruby=ruby)[0]
        self.assertEqual([x[2] for x in data["literal_candidates"]],[604,609,621])
        self.assertEqual([x[1] for x in data["opacity"]],["pbWarpToMap","player_new_map_id"])
