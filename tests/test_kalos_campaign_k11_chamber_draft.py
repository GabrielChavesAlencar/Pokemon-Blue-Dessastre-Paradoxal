"""Synthetic collision controls only; they do not impersonate the FRLG pin."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa/kalos_campaign"))
from k11_chamber_draft import DESIGN, INDOOR, candidate, pinned_members, verify_masks


class ChamberDraft(unittest.TestCase):
    def setUp(self):
        self.design = json.loads(DESIGN.read_text())
        self.matrix, self.walkable, self.distances = candidate(self.design)
        self.slots = {value[0] for value in INDOOR.values()}
        self.passages, self.priorities = [15] * 1200, [0] * 1200
        self.floor = INDOOR["floor"][0]
        self.passages[self.floor] = 0

    def test_geometry_uses_one_threshold_only(self):
        self.assertEqual(64, len(self.walkable))
        self.assertEqual(7, self.distances[(8,5)])
        self.assertEqual(1, self.distances[(8,13)])
        self.assertTrue({(8,4), (8,2)}.isdisjoint(self.walkable))
        self.design["grid"][0] = "." + self.design["grid"][0][1:]
        with self.assertRaisesRegex(ValueError, "extra exit"):
            candidate(self.design)

    def test_missing_or_unpinned_bytes_are_refused(self):
        with TemporaryDirectory() as root:
            path = Path(root)
            with self.assertRaisesRegex(ValueError, "missing or off-pin"):
                pinned_members(path)
            (path / "Data").mkdir()
            (path / "Data/Map007.rxdata").write_bytes(bytes(11087))
            with self.assertRaisesRegex(ValueError, "unverified source bytes"):
                pinned_members(path)

    def test_mock_full_masks_then_refuse_unknown_directional_and_overlay_collision(self):
        def verify(used=None):
            return verify_masks(self.matrix,self.walkable,self.slots if used is None else used,
                                self.passages,self.priorities,1200)
        self.assertEqual(64,verify())
        with self.assertRaisesRegex(ValueError, "unproven tile"):
            verify(self.slots - {self.floor})
        self.passages[self.floor]=1
        with self.assertRaisesRegex(ValueError, "directional"):
            verify()
        self.passages[self.floor]=0
        self.priorities[self.floor]=1
        with self.assertRaisesRegex(ValueError, "overlap"):
            verify()
        self.priorities[self.floor]=0
        self.passages[INDOOR["wall"][0]]=0
        with self.assertRaisesRegex(ValueError, "mask disagrees"):
            verify()


if __name__ == "__main__":
    unittest.main()
