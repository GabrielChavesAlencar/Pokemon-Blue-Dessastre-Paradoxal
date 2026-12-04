"""Synthetic collision controls only; they do not impersonate the FRLG pin."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa/kalos_campaign"))
from k11_chamber_draft import DESIGN, EXPECTED, INDOOR, PINS, candidate, pinned_members, verify_masks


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

    def test_recorded_source_audit_stays_scoped(self):
        observation = json.loads(DESIGN.with_name("k11_chamber_role7_observation.json").read_text())
        source = json.loads(PINS.read_text())["frlg_archive"]
        self.assertEqual((source["sha256"],source["size"]),
                         (observation["frlg_archive"],observation["frlg_archive_bytes"]))
        self.assertEqual(EXPECTED, {k:tuple(v) for k,v in observation["verified_members"].items()})
        self.assertEqual(("7",3,"Interior general",len(self.walkable)),
                         (observation["palette_role"],observation["donor_tileset_index"],
                          observation["donor_sheet"],observation["passable_cells"]))
        self.assertEqual({role:tile[0] for role,tile in INDOOR.items()},
                         {role:slot["id"] for role,slot in observation["slots"].items()})
        self.assertEqual([(0,0),(15,0),(15,0)],
                         [(observation["slots"][role]["directions_mask"],observation["slots"][role]["priority"])
                          for role in ("floor","wall","trim")])
        self.assertEqual("recorded_author_table_observation_not_mounted",observation["classification"])
        self.assertIs(observation["installation"],False)
        self.assertIsNone(observation["map_id"])
        self.assertIsNone(observation["portal"])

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
