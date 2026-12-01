import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_route13_north_windows','qa/kalos_fossil_windows','scripts/regions')]
import route13_north_case as c

class Route13NorthProof(unittest.TestCase):
    def test_aliases_exclude_index_physical_files_and_reserved_ids(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(got,{c.HILL:4,c.NORTH:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_original_route13_north_doors_and_poi_only(self):
        l=c.w.opening_layouts(route13_fly_mode=True)
        self.assertEqual(c.SCOPE,(c.HILL,c.NORTH))
        self.assertEqual(l[c.HILL]['links'][c.NORTH],{'trigger':[18,23],'standing':[18,22],'event':4})
        self.assertEqual(tuple(l[c.NORTH]['links'][c.HILL]['trigger']),(13,0))
        self.assertEqual(tuple(l[c.NORTH]['links']),(c.HILL,))
        self.assertIn((2202,(18,12),'KALOS_R13_POWER_SIGN','trail_sign'),c.r13.ACTIONS[c.NORTH])
        self.assertIn((2203,(6,14),'KALOS_R13_BURN_HEAL','burn_heal'),c.r13.ACTIONS[c.NORTH])
