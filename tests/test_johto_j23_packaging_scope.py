"""Test packaging labels and non-promotion from authored files only."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts/regions"))
from johto_j23_packaging_scope import SCHEMA, OFFLINE, PREVIEW, audit, repo_audit
from install_johto import audit as legacy_readonly


class JohtoJ23ScopeTests(unittest.TestCase):
    def test_real_checked_in_plans_cannot_be_public_or_playable(self):
        data = repo_audit()
        self.assertEqual(data["offline"], {"source_maps":82,"pbs_files":6,"installable":False})
        self.assertEqual(data["private_preview"]["map_count"], 100)
        self.assertFalse(data["private_preview"]["native_gameplay_attested"])
        self.assertEqual(data["formal_legacy_release"]["proof_count"],13)
        self.assertFalse(data["package_written"])

    def test_negative_mutations_distinguish_legacy_namespace_and_readiness(self):
        for kind in ("offline", "private", "namespace", "android", "preflight"):
            with self.subTest(kind=kind):
                manifest = json.loads((ROOT/OFFLINE).read_text("utf-8"))
                schema = json.loads((ROOT/SCHEMA).read_text("utf-8"))
                preview = (ROOT/PREVIEW).read_text("utf-8")
                preflight = legacy_readonly(ROOT)
                if kind == "offline":
                    manifest["safety"]["can_install"] = True
                if kind == "private":
                    preview = preview.replace('"fully_playable": False', '"fully_playable": True')
                if kind == "namespace":
                    schema["$defs"]["position"]["prefixItems"][0]["minimum"] = 1000
                if kind == "android":
                    schema["properties"]["checks"]["required"].remove("joiplay_gameplay")
                if kind == "preflight":
                    preflight["apply_supported"] = True
                with self.assertRaises(ValueError):
                    audit(manifest,schema,preview,preflight)
