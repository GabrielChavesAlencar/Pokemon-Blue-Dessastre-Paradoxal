"""Use the actual reviewed Johto MapID ledger, not fabricated input."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
import johto_j19_mapid_bindings as bridge


@unittest.skipUnless(os.environ.get("JOHTO_MAPID_REFERENCE_LEDGER"), "Reviewed MapID Lab ledger not staged")
class JohtoJ19MapIdBindingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ledger = os.environ.get("JOHTO_MAPID_REFERENCE_LEDGER")
        if not ledger:
            raise RuntimeError("Run with the exact reviewed MapID Lab ledger")
        cls.raw = Path(ledger).read_bytes()

    def test_projects_all_expected_typed_source_identities(self):
        rows = bridge.bindings_from_reviewed_ledger(self.raw)
        self.assertEqual([b.map_id for b in rows], [1028, 1029, 1054, 1055, 1056, 1057, 1058, 1010, 1059, 1060, 1061])
        self.assertEqual([b.source_id for b in rows], [106, 107, 133, 134, 135, 136, 137, 88, 138, 139, 140])
        east = next(x for x in rows if x.role == "JOHTO_DARK_CAVE_EAST")
        self.assertEqual(east.map_file, "Data/Map1060.rxdata")
        self.assertEqual(east.stable_key, "johto:author:map_139")
        self.assertEqual(east.source_sha256, "e379798fa9fc4527d6092694d7e2fdd0c6b253900012c98af8fe1a9946b008fa")
        with self.assertRaises(FrozenInstanceError):
            east.map_id = 628

    def test_pinned_bytes_are_required(self):
        for candidate in (self.raw + b" ", b"{}", b" " * 65537, self.raw.decode()):
            with self.subTest(kind=type(candidate)):
                with self.assertRaisesRegex(ValueError, "diferem da revisão"):
                    bridge.bindings_from_reviewed_ledger(candidate)

    def test_every_untrusted_number_or_alias_fails_closed(self):
        valid = json.loads(self.raw)
        for mutation in ("stock", "kalos", "bool", "duplicate-destination", "bad-key",
                         "duplicate-source", "alias", "missing", "bad-title", "bad-digest"):
            with self.subTest(mutation=mutation):
                data = deepcopy(valid)
                east = next(row for row in data["maps"] if row["source_id"] == 139)
                if mutation == "stock":
                    east["id"] = 628
                elif mutation == "kalos":
                    east["id"] = 5001
                elif mutation == "bool":
                    east["id"] = True
                elif mutation == "duplicate-destination":
                    east["id"] = 1061
                elif mutation == "bad-key":
                    east["key"] = "hoenn:author:map_139"
                elif mutation == "duplicate-source":
                    east.update(source_id=140, key="johto:author:map_140")
                elif mutation == "alias":
                    data["legacy_aliases"] = [{"source_id": 139, "id": 628}]
                elif mutation == "missing":
                    data["maps"].remove(east)
                elif mutation == "bad-title":
                    east["title"] = "Dark Cave West"
                elif mutation == "bad-digest":
                    east["sha256"] = "x" * 64
                with self.assertRaises(ValueError):
                    bridge._project(data)

    def test_duplicate_json_fields_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Chave repetida"):
            json.loads('{"maps": [], "maps": []}', object_pairs_hook=bridge._unique_object)


if __name__ == "__main__":
    unittest.main()
