import unittest
from kanto_reindexed_build import pinned_allocate

class RemapAllocation(unittest.TestCase):
    def test_explicit_slots_for_subset_and_prior_stock_preserved(self):
        maps={5:276,7:278,86:347,93:352}
        self.assertEqual(pinned_allocate(maps,{93:"LAVENDER"},set(range(1,276))),{93:352})
        self.assertEqual(pinned_allocate(maps,{5,86},set(range(1,276))),{5:276,86:347})
        for args in [({5,12},{1},None),({5},{276},None),({5},{1},{5:300})]:
            with self.assertRaises(ValueError):
                pinned_allocate(maps,*args)
