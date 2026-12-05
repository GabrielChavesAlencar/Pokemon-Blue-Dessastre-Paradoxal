import hashlib
import types
import unittest
from unittest.mock import patch
import zlib

import paldea_a03l_player_home_native_boot as boot
import paldea_cabo_poco_native as native


class ParkedHouseBoot(unittest.TestCase):
    @staticmethod
    def marshal(compiler=b"synthetic compiler bytes", main=b"    Compiler.main\n    Game.set_up_system\n"):
        rows=[[1,boot.RubyString(b"Compiler_MapsAndEvents"),boot.RubyString(zlib.compress(compiler))],
              [2,boot.RubyString(b"Main"),boot.RubyString(zlib.compress(main))]]
        return b"\x04\x08"+boot.dump(rows)

    def test_exact_observer_wiring_and_no_battle_dispatch(self):
        compiler=b"synthetic compiler bytes"
        fixture=self.marshal(compiler)
        with patch.object(boot.home.academy,"COMPILER_EVENTS_SHA",hashlib.sha256(compiler).hexdigest()):
            result=boot.inject(fixture)
        stream=boot.Marshal(result)
        chunks=stream.read()
        self.assertEqual(zlib.decompress(chunks[0][2]),compiler)
        main=zlib.decompress(chunks[1][2]).decode()
        for text in ('load "Data/paldea_a04ab_museum_compiler_witness.rb"',
                     'when "prepare"', 'Map8000.rxdata', 'Map8027.rxdata',
                     'when "home"', 'PaldeaA03lHomeBoot.run'):
            self.assertEqual(main.count(text),1)
        self.assertNotIn("PaldeaNemonaFightNative.run",main)

    def test_refuses_unknown_native_compiler_and_nonce_replay(self):
        with self.assertRaisesRegex(ValueError,"unsupported Map300 compiler"):
            boot.inject(self.marshal())
        nonce="a"*24
        good=f"{nonce}\n{boot.home.MARKER}\n106\n4\n6\n2 floors\nno_owner_change\nno_save\n".encode()
        self.assertEqual(boot.verify_witness(good,nonce)["native_transfers"],4)
        for forged in (good.replace(b"106",b"105"),good.replace(b"no_save",b"save"),good+b"trailer"):
            with self.assertRaisesRegex(ValueError,"missing exact fresh"):
                boot.verify_witness(forged,nonce)
        with self.assertRaisesRegex(ValueError,"missing exact fresh"):
            boot.verify_witness(good,"b"*24)

    def test_new_branch_does_not_relax_existing_guard(self):
        env={"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":boot.PILOT_REPOSITORY,
             "RUNNER_ENVIRONMENT":"github-hosted","GITHUB_REF":boot.home.BRANCH}
        with patch.object(native,"os",types.SimpleNamespace(name="nt",getenv=env.get)):
            self.assertFalse(native.kanto_prepare_runner())
            self.assertTrue(native.kanto_prepare_runner(allow_home=True))
            self.assertFalse(native.kanto_prepare_runner(allow_academy=True))
            env["RUNNER_ENVIRONMENT"]="self-hosted"
            self.assertFalse(native.kanto_prepare_runner(allow_home=True))
            env["RUNNER_ENVIRONMENT"]="github-hosted"
            env["GITHUB_REPOSITORY"]="other/repo"
            self.assertFalse(native.kanto_prepare_runner(allow_home=True))
        print("MAPID_PALDEA_A03L_HOME_BOOT_PARKED_LINUX_PREFLIGHT_OK")


if __name__=="__main__":
    unittest.main()
