import unittest
from pathlib import Path
import zlib

from qa.mapid_lab.unova_windows_trial_scope import OPTION, baseline
from qa.mapid_lab.unova_windows_trial_compile import expand_compiler_archive, guard, rows
from scripts.mapid_windows.runtime_prepare import inject
from scripts.official_rules.prepare_restore import dump


class TestWindowsTrialCompile(unittest.TestCase):
    def test_detached_compiler_with_exact_existing_windows_injector(self):
        before=baseline(Path.cwd())
        after=before|{4078}
        nonce="a"*32
        normal=b"    PluginManager.runPlugins\n    Compiler.main\n    Game.set_up_system\n"
        previous=inject(b"\x04\x08"+dump([[0,b"Stub",zlib.compress(b"# untouched")],
                                  [1,b"Main",zlib.compress(normal)]]),nonce,physical_ids=sorted(before))
        payload=expand_compiler_archive(previous,before,after,after,nonce=nonce,opt_in=OPTION)
        a,b=rows(previous),rows(payload)
        self.assertEqual(a[0],b[0])
        self.assertEqual(zlib.decompress(a[1][2]).decode().replace(guard(before),guard(after)),
                         zlib.decompress(b[1][2]).decode())
        with self.assertRaises(ValueError):
            expand_compiler_archive(previous,before,after,after,nonce="b"*32,opt_in=OPTION)
        with self.assertRaises(ValueError):
            expand_compiler_archive(previous,before,after|{4047},after|{4047},nonce=nonce,opt_in=OPTION)
