import unittest
from baseline import canonical_id, collect


class TestBaseline(unittest.TestCase):
    def test_canonical_padded_names_and_larger_ids(self):
        for i in (1, 77, 999, 1000, 1001, 9999, 10000):
            self.assertEqual(canonical_id(f"Data/Map{i:03d}.rxdata"), i)
        for raw in ("000", "01000", "10001", "1", "00001", "100001"):
            with self.assertRaises(ValueError):
                canonical_id(f"Data/Map{raw}.rxdata")

    def test_sparse_index_includes_legacy_and_extended(self):
        tree = [{"path": "Data/MapInfos.rxdata", "sha": "index", "type": "blob"}]
        for i in (999, 1000, 10000):
            tree.append({"path": f"Data/Map{i}.rxdata", "sha": str(i), "type": "blob"})
        self.assertEqual(collect(tree, [[999, 0], [1000, 999], [10000, 0]])[0], "index")
        for bad in ([[999, 0]], [[999, 0], [999, 0], [1000, 999], [10000, 0]]):
            with self.assertRaises(ValueError):
                collect(tree, bad)
        with self.assertRaises(ValueError):
            collect(tree + [tree[-1]], [[999, 0], [1000, 999], [10000, 0]])
