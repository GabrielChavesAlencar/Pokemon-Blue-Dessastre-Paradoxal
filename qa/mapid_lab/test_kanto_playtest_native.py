"""No engine execution: validate the inactive native driver and receipt fences."""
import copy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import zlib

from qa.mapid_lab import kanto_playtest_native as fixture
from scripts.official_rules.prepare_restore import Marshal, dump

REV = "c" * 40
NONCE = "e" * 32
BGM = ("BLUE_KANTO_MUSIC_V1\tKANTO\t" + "a"*64 + "\nSCOPE\t348\tROUTE_10\t0\n"
       "SCOPE\t352\tLAVENDER_TOWN\t0\nMAP\t352\tKanto/1-38. Lavender Town.mp3\t100\t100\n").encode()


class NativePlaytestContract(unittest.TestCase):
    def test_injection_is_only_in_main_and_requires_exact_provider_boundary(self):
        initial=b"    Game.set_up_system\n"+fixture.ANCHOR.encode()+b"\n    run_stock_title\n"
        stub=zlib.compress(b"module Stock; end")
        raw=b"\x04\x08"+dump([[101,b"Stock",stub],[102,b"Main",zlib.compress(initial)]])
        result=Marshal(fixture.inject(raw)).read()
        self.assertEqual(result[0],[101,b"Stock",stub])
        patched=zlib.decompress(result[1][2])
        self.assertIn(b'load "Data/blue-mapid-kanto-playtest-qa.rb"',patched)
        self.assertIn(b'if ENV["BLUE_MAPID_KANTO_PLAYTEST_PROOF"]',patched)
        self.assertIn(b"    run_stock_title\n",patched)
        invalid=b"\x04\x08"+dump([[1,b"Main",zlib.compress(initial*2)]])
        with self.assertRaisesRegex(ValueError,"provider anchor"):
            fixture.inject(invalid)
        with self.assertRaisesRegex(ValueError,"provider anchor"):
            fixture.inject(fixture.inject(raw))

    def test_compiled_connection_normalizes_reversed_native_row_only(self):
        row = [352,b"N",3,348,b"S",2]
        self.assertEqual(fixture.one_seam([row]),[348,"S",2,352,"N",3])
        for rows in ([row,row],[],[[352,b"S",0,348,b"N",0]],[[352,b"N",-3,348,b"S",2]]):
            with self.assertRaises(ValueError):
                fixture.one_seam(rows)

    def test_native_autoplay_fallback_for_map_without_kanto_override(self):
        result=fixture.exact_music(BGM,{"348":["Route soundtrack",80,100]})
        self.assertEqual(result,{"348":["Route soundtrack",80,100],
                                 "352":["Kanto/1-38. Lavender Town.mp3",100,100]})
        with self.assertRaisesRegex(ValueError,"no exact native autoplay"):
            fixture.exact_music(BGM)
        with self.assertRaisesRegex(ValueError,"nonplayable"):
            fixture.exact_music(BGM.replace(b"LAVENDER_TOWN\t0",b"LAVENDER_TOWN\t1"))
        with self.assertRaisesRegex(ValueError,"invalid route music"):
            fixture.exact_music(BGM.replace(b"Kanto/1-38. Lavender Town.mp3",b"Kanto/../else.mp3"))

    def test_receipt_needs_active_bench_field_and_full_darkness_reduction(self):
        expected=dict(nonce=NONCE,revision=REV,save_created=False,
                      potions=dict(field=12,battle_active=12,battle_bench=12,amounts=[20,60,120]),
                      flash=dict(dark_map=350,radius=[64,176],native_effect=True,
                                 thunder_required=True,waterfall_preserved=True,moves_unchanged=True))
        self.assertEqual(fixture.read_mechanics(json.dumps(expected).encode(),NONCE,REV),expected)
        for key,value in [("save_created",True),("nonce","d"*32)]:
            with self.assertRaisesRegex(ValueError,"receipt scope"):
                fixture.read_mechanics(json.dumps(expected|{key:value}).encode(),NONCE,REV)
        value=copy.deepcopy(expected)
        value["flash"]["native_effect"]=False
        with self.assertRaisesRegex(ValueError,"Flash cases"):
            fixture.read_mechanics(json.dumps(value).encode(),NONCE,REV)

    def test_no_runner_environment_refuses_before_module_or_filesystem_access(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaisesRegex(ValueError,"authorized disposable"):
                fixture.run(Path("/fixture"),Path("/fixture/mesa"),REV)
