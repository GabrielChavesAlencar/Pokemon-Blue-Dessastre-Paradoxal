from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_route14_laverre_windows','qa/kalos_fossil_windows','scripts/regions')]
import route14_laverre_case as c

class Route14LaverreProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.TRAIL:4,c.PLAZA:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_dry_author_route_and_no_optional_gate(self):
        edge=(c.TRAIL,c.PLAZA)
        self.assertEqual(c.SCOPE,('R14','LAVERRE_ENTRADA'))
        self.assertIn(edge,c.trail.EDGES)
        self.assertNotEqual(edge,c.trail.GATE)
        self.assertEqual(len(c.trail.water_cells(c.TRAIL)),124)
        layout=c.w.opening_layouts(laverre_trail_mode=True)
        self.assertEqual(layout[c.TRAIL]['links'][c.PLAZA]['trigger'],[17,0])
        self.assertEqual(layout[c.PLAZA]['links'][c.TRAIL]['trigger'],[12,17])
        self.assertEqual(set(layout[c.PLAZA]['links']),{c.TRAIL})
        self.assertEqual(c.trail.ACTIONS[c.PLAZA],((3101,(12,9),"KALOS_LAVERRE_FRONTIER_SIGN","frontier"),))
        self.assertNotIn("KalosLaverreServices.rb",c.RUNTIME)
        self.assertNotIn("KalosLaverreGym.rb",c.RUNTIME)

    def test_sparse_pinned_native_harness(self):
        harness=c.native_harness()
        self.assertIn(b"module KalosRoute14LaverreWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosRoute14LaverreWindowsProof.run",c.HOOK)
