import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_coumarine_fly_hm_windows','qa/kalos_fossil_windows','scripts/regions')]
import coumarine_fly_hm_case as c

class CoumarineFlyHmProof(unittest.TestCase):
    def test_aliases_exclude_index_physical_files_and_reserved_ids(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(got,{c.MARINA:4,c.LOWER:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_original_sycamore_is_only_local_hm_event(self):
        self.assertIn((2001,(5,7),'KALOS_COUMARINE_SYCAMORE','fly_hm'),c.rail.ACTIONS[c.LOWER])
        self.assertEqual(c.SCOPE,(c.MARINA,c.LOWER))
        layouts=c.w.opening_layouts(coumarine_rail_mode=True,tower_mega_mode=True)
        self.assertEqual(layouts[c.MARINA]['links'][c.LOWER]['trigger'],[23,7])
        self.assertEqual(layouts[c.LOWER]['links'][c.MARINA]['trigger'],[9,14])
