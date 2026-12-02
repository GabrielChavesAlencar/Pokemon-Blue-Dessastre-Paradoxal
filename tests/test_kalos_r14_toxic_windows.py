from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_r14_toxic_windows','qa/kalos_fossil_windows','scripts/regions')]
import r14_toxic_case as c


class R14ToxicProof(unittest.TestCase):
    def test_alias_does_not_override_stock_or_compiled_ref(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),{c.TRAIL:4})
        with self.assertRaises(ValueError):
            c.aliases(index,['Map002.rxdata'],set())

    def test_exact_author_event_and_untouched_ponds(self):
        self.assertEqual(c.SCOPE,("R14",))
        self.assertEqual(c.trail.ACTIONS[c.TRAIL][-1],(3104,(21,4),"KALOS_R14_HEX_GIFT","toxic"))
        self.assertEqual(len(c.trail.water_cells(c.TRAIL)),124)
        self.assertNotIn((21,5),c.trail.water_cells(c.TRAIL))

    def test_stock_toxic_registry_fails_closed_on_wrong_blob_or_move(self):
        class Item:
            name="GameData::Item"
            attrs={"@id":"TM06","@real_name":b"TM06","@pocket":9,"@field_use":5,
                   "@consumable":True,"@move":"TOXIC"}
        with self.assertRaises(ValueError):
            c.check_toxic_registry(b"wrong pinned blob")
        with patch.object(c.w,"git_blob",return_value="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"), patch.object(c,"loads",return_value={"TM06": Item}):
            self.assertIs(c.check_toxic_registry(b"fixture"), Item)
            with patch.dict(Item.attrs,{"@move":"WATERFALL"}), self.assertRaises(ValueError):
                c.check_toxic_registry(b"fixture")

    def test_exact_isolated_native_harness(self):
        content=c.native_harness()
        for snippet in (c.PROOF.encode("ascii"),b"KALOS_R14_HEX_GIFT",b"stock.field_use==5",
                        b"receiver.owner==Object",b"R14_TOXIC_COLD_ACTION_REFUSED",
                        b"!defined?(BlueKalosBallFactory)",b"copy.remove(:TM06,wanted)"):
            self.assertIn(snippet,content)
        self.assertNotIn("KalosBallFactory.rb",c.RUNTIME)
        self.assertNotIn(b"compile_items",content)

    def test_boot_hook_matches_loaded_ruby_module(self):
        source=c.native_harness().decode("utf-8")
        self.assertIn('load "Data/r14-toxic-windows-qa.rb"',c.HOOK)
        boot_calls=[line.strip() for line in c.HOOK.splitlines() if line.strip().endswith(".run")]
        declarations=[line.split()[1] for line in source.splitlines() if line.startswith("module ")]
        self.assertEqual(declarations,["KalosR14ToxicWindowsProof"])
        self.assertEqual(boot_calls,[name+".run" for name in declarations])
