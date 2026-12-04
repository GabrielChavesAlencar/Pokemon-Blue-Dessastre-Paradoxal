import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from johto_j22_portal_status import RECEIPTS, audit, load, project


class JohtoPortalStatusTests(unittest.TestCase):
    def inputs(self):
        return [load(ROOT, path) for path in (
            RECEIPTS, "data/regions/johto-progress.json", "site/public/data/johto-preview.json",
            "site/public/data/regions.json")]

    def test_checked_in_snapshot_keeps_three_distinct_evidence_classes_and_no_campaign_playability(self):
        proof = audit()
        self.assertEqual((proof["campaign_playable"], proof["campaign_tested"], proof["campaign_total"]), (0, 0, 13))
        self.assertFalse(proof["public_release"])
        self.assertEqual(set(proof["separate_evidence"].values()),
                         {"native_travel_lab", "native_terrain_lab", "authored_source_only"})

    def test_neither_a_native_npc_or_terrain_pass_nor_pbs_code_can_promote_a_phase(self):
        original = self.inputs()
        for i in range(3):
            with self.subTest(receipt=i):
                args = copy.deepcopy(original)
                args[0]["receipts"][i]["accepted_campaign_phase_ids"] = [4]
                with self.assertRaisesRegex(ValueError, "scope mismatch"):
                    project(*args)
        original[0]["receipts"][2]["kind"] = "native_terrain_lab"
        with self.assertRaisesRegex(ValueError, "scope mismatch"):
            project(*original)

    def test_no_claim_from_loose_counter_phase_or_catalog_edit(self):
        for kind in ("counter", "phase", "catalog", "regional_label", "release"):
            with self.subTest(kind=kind):
                a = self.inputs()
                if kind == "counter":
                    a[1]["progress"]["playable_gameplay_phases"]["verified"] = 1
                elif kind == "phase":
                    a[1]["phases"][3]["gameplay_playable"] = True
                elif kind == "catalog":
                    a[2]["encounters_verified"] = 36
                elif kind == "regional_label":
                    a[3]["regions"]["JOHTO"]["status"] = "playable"
                else:
                    a[0]["existing_portal_scope"]["public_release"] = True
                with self.assertRaises(ValueError):
                    project(*a)

    def test_current_johto_pilot_route_distinguishes_catalog_from_legacy_preview(self):
        source = (ROOT / "site/src/assets/app.js").read_text(encoding="utf-8")
        pilot = (ROOT / "site/src/assets/regional-pilot.js").read_text(encoding="utf-8")
        self.assertIn("['johto','hoenn','sinnoh']", source)
        self.assertIn("await loadPilotCatalog(region)", source)
        self.assertIn("pilotIndex(data,route)", source)
        self.assertIn("fetch('/data/'+region+'-pilot.json')", pilot)
        self.assertIn("Em validação", pilot)
        self.assertIn("esc(data.note)", pilot)
        self.assertEqual(load(ROOT, "site/public/data/johto-pilot.json")["region"], "johto")
        note = self.inputs()[0]["recommended_pilot_note"]
        self.assertIn("não comprova", note)
        self.assertIn("não valida a campanha", note)
