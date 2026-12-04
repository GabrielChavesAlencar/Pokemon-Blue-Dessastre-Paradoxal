"""J00 source-only regression; no game tree or player data."""
import json
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
from johto_j00_inventory import audit
from johto_visual import NEW_MAPS


class JohtoJ00InventoryTests(unittest.TestCase):
    def setUp(self):
        self.preview = (ROOT / "scripts/regions/johto_main_preview.py").read_text("utf-8")
        self.offline = json.loads((ROOT / "data/regions/johto-stage12-package-contract.json").read_text("utf-8"))
        self.record = (ROOT / "docs/MAPIDS_REGISTRO_CENTRAL.md").read_text("utf-8")

    def test_known_82_to_100_and_collision_reconciled_without_mounting(self):
        r = audit(self.preview, self.offline, self.record, NEW_MAPS)
        self.assertEqual(r["preview_slots_reconciled"], 100)
        self.assertEqual(r["offline_slots"], 82)
        additions = r["legacy_preview_additions"]
        self.assertEqual([a["legacy_map_id"] for a in additions], list(range(682, 700)))
        self.assertEqual(additions[0]["label"], "Casa da vizinha de New Bark")
        self.assertEqual(additions[-1]["label"], "Casa em Ecruteak")
        self.assertTrue(all(not a["may_reserve_new_id"] for a in additions))
        self.assertEqual(r["kanto_collisions_never_to_overwrite"], list(range(609, 622)))
        self.assertEqual(r["hoenn_or_other_out_of_legacy_scope"], list(range(700, 709)))
        self.assertEqual(r["physical_bytes_examined"], 0)
        self.assertFalse(r["can_install"])

    def test_missing_name_wrong_parent_malformed_range_and_missing_record_fail(self):
        wrong_parents = dict(NEW_MAPS)
        wrong_parents[682] = ("Nome acidental", 9001)
        missing = dict(NEW_MAPS)
        missing.pop(682)
        scenarios = [(self.preview, self.record, wrong_parents), (self.preview, self.record, missing),
                     (self.preview.replace("range(600, 700)", "range(600, 701)", 1), self.record, NEW_MAPS),
                     (self.preview, self.record.replace("Kanto × Johto", "Linha ausente"), NEW_MAPS)]
        for preview, record, visual in scenarios:
            with self.assertRaises(ValueError):
                audit(preview, self.offline, record, visual)

    def test_offline_cannot_grant_installation(self):
        offline = deepcopy(self.offline)
        offline["safety"]["can_install"] = True
        with self.assertRaisesRegex(ValueError, "não deve autorizar"):
            audit(self.preview, offline, self.record, NEW_MAPS)


if __name__ == "__main__":
    unittest.main()
