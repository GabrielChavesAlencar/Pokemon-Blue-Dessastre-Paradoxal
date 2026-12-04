import unittest
from pathlib import Path
from alola_seam_iki_windows import cli

class TestHostedCommand(unittest.TestCase):
    exact_action_paths=(
        ".blue-work/kanto-mapid-reindexed-178",
        r"D:\\a\\_temp\\blue-ap06g-kanto.json",
        r"D:\\a\\_temp\\blue-ap06g-mesa",
        r"D:\\a\\_temp\\blue-ap06g-native.json",
    )
    def test_exact_four_positional_windows_workflow_inputs(self):
        action,args=cli(list(self.exact_action_paths))
        self.assertEqual("native",action)
        self.assertEqual(tuple(map(Path,self.exact_action_paths)),args)
        using=["alola_seam_iki_windows.py", *self.exact_action_paths]
        self.assertEqual((action,args),cli(using[1:]))
    def test_missing_workflow_input_fails_instead_of_dry_run(self):
        with self.assertRaisesRegex(SystemExit,"GAME KANTO_RECEIPT MESA NATIVE_RECEIPT"):
            cli(list(self.exact_action_paths[:3]))
    def test_cli_modes_are_distinct(self):
        self.assertEqual(("emit",()),cli(["--emit-ruby"]))
        self.assertEqual(("kanto",(Path("kanto.json"),)),cli(["--prepare-kanto","kanto.json"]))
        with self.assertRaises(SystemExit):
            cli(["--invalid", *self.exact_action_paths[:3]])
