import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_power_grid_windows','qa/kalos_fossil_windows','scripts/regions')]
import power_grid_case as c

class PowerGridProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        idx={2:None,5:None}
        self.assertEqual(c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.GALLERY:4,c.COMMAND:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_original_console_and_local_two_map_scope(self):
        self.assertEqual(c.SCOPE,('USINA_GERADOR','USINA_COMANDO'))
        self.assertEqual(c.gen.ACTIONS[c.COMMAND][2],(2703,(13,6),'KALOS_POWER_GRID_CONTROL','restore_grid'))
        self.assertIn('KalosPowerGenerator.rb',c.RUNTIME)
        self.assertNotIn('KalosLumioseNorth.rb',c.RUNTIME)
