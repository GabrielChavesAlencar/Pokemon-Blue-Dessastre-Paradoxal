import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_coumarine_hill_windows','qa/kalos_fossil_windows','scripts/regions')]
import coumarine_hill_case as c

class CoumarineHillProof(unittest.TestCase):
    def test_no_alias_from_stock_physical_files_or_reserved_metadata(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(dict(got),{c.UPPER:4,c.HILL:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_original_hill_layout_and_guard_action_without_mounted_future_maps(self):
        layouts=c.w.opening_layouts(coumarine_rail_mode=True,tower_mega_mode=True)
        self.assertEqual(set(c.SCOPE),{c.UPPER,c.HILL})
        for source,other,tile,standing in ((c.UPPER,c.HILL,[8,12],[8,11]),(c.HILL,c.UPPER,[9,9],[9,10])):
            src=layouts[source]['links'][other]
            self.assertEqual((src['trigger'],src['standing'],src['event']),(tile,standing,1))
        self.assertEqual(c.rail.ACTIONS[c.HILL],((2001,(18,10),'KALOS_COUMARINE_HILL_SIGN','hill_sign'),))
