from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_r07_berries_windows','qa/kalos_fossil_windows','scripts/regions')]
import r07_berries_case as c


class R07BerriesProof(unittest.TestCase):
    def test_alias_does_not_override_stock_or_compiled_ref(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),dict(zip(c.SCOPE,(4,6))))
        with self.assertRaises(ValueError):
            c.aliases(index,['Map002.rxdata'],set())

    def test_exact_authored_field_actors(self):
        self.assertEqual(c.SCOPE,("R07_OESTE","CAMPOS_BERRIES"))
        actors=c.river.NPCS[c.FIELD]
        self.assertEqual(len(actors),37)
        self.assertEqual(actors[:2],((1200,(10,18),"KALOS_R07_BERRY_CARETAKER","caretaker"),
                                      (1201,(4,5),"KALOS_R07_PLOT_01","plot(1)")))

    def test_boot_hook_matches_loaded_ruby_module(self):
        source=c.native_harness().decode("utf-8")
        self.assertIn('load "Data/r07-berries-windows-qa.rb"',c.HOOK)
        calls=[line.strip() for line in c.HOOK.splitlines() if line.strip().endswith(".run")]
        declarations=[line.split()[1] for line in source.splitlines() if line.startswith("module ")]
        self.assertEqual(declarations,["KalosR07BerriesWindowsProof"])
        self.assertEqual(calls,[name+".run" for name in declarations])
        for item in (c.PROOF,"pbGetTimeNow","bag_matches?(bag,4,5)","r07_seed_gift_ORANBERRY"):
            self.assertIn(item,source)

    def test_no_additional_payload(self):
        self.assertEqual(set(c.RUNTIME),{"KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb",
                                        "KalosRouteSeven.rb","KalosRiverServices.rb"})

    def test_walk_compares_deep_story_contents_and_names_each_guard(self):
        source=c.native_harness().decode("utf-8")
        self.assertIn("baseline=Marshal.load(Marshal.dump(flags))",source)
        self.assertIn("story_contents: flags.eql?(baseline)",source)
        self.assertIn("failed=guards.reject { |_,ok| ok }.keys",source)
        self.assertIn('witness={"seed"=>"ORANBERRY","planted_at"=>soil.fetch("planted_at"),"waterings"=>0,"last_watered"=>nil}',source)
        self.assertNotIn("Marshal.dump(flags)==",source)
