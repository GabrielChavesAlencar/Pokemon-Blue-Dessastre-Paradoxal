from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ("qa/kalos_r13_dust_windows","qa/kalos_fossil_windows","scripts/regions")]
import r13_dust_case as c


class R13DustProof(unittest.TestCase):
    def test_alias_does_not_override_stock_or_compiled_ref(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,["Map002.rxdata","Map005.rxdata","Map010.rxdata"],{1,3,7,8,9}),dict(zip(c.SCOPE,(4,6))))
        with self.assertRaises(ValueError):
            c.aliases(index,["Map002.rxdata"],set())

    def test_scoped_exact_binding_requires_all_stock_species(self):
        ids={"COUMARINE_ALTA":6,"R13_NORTE":4}
        with patch.object(c.dust,"catalogue",return_value={"DUGTRIO","TRAPINCH","GIBLE"}):
            binding=c.north_binding(Path("."),ids).decode("ascii")
            self.assertIn("4 => [[8, 10, 12, 12].freeze, [18, 8, 20, 10].freeze, [18, 15, 22, 17].freeze]",binding)
            self.assertIn("[20, :GIBLE, 26, 28]",binding)
            self.assertNotIn("6 =>",binding)
            with self.assertRaises(ValueError):
                c.north_binding(Path("."),dict(ids,R13_SUL=7))
        with patch.object(c.dust,"catalogue",return_value={"DUGTRIO","TRAPINCH"}),self.assertRaises(ValueError):
            c.north_binding(Path("."),ids)

    def test_boot_hook_matches_loaded_ruby_module(self):
        source=c.native_harness().decode("utf-8")
        self.assertIn('load "Data/r13-dust-windows-qa.rb"',c.HOOK)
        calls=[line.strip() for line in c.HOOK.splitlines() if line.strip().endswith(".run")]
        declarations=[line.split()[1] for line in source.splitlines() if line.startswith("module ")]
        self.assertEqual(declarations,["KalosR13DustWindowsProof"])
        self.assertEqual(calls,[name+".run" for name in declarations])
        for token in (c.PROOF,"bitmap.get_pixel(1,9).alpha>0","rendered.disposed? && bitmap.disposed?",
                      'dust.route_map.nil?',"@steps"):
            self.assertIn(token,source)
        self.assertNotIn("dust.on_step",source)
        self.assertNotIn("dust.spawn",source)
        self.assertEqual(len(c.dust.cells(c.NORTH)),39)
