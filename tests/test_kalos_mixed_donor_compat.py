"""Tests for detached compatibility only; no registry or real candidate."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from qa.kalos_opening import mixed_donor_compat as compat


class ReadOnlyCompatTest(unittest.TestCase):
    def test_bad_evidence_fails_before_looking_at_game(self):
        with patch.object(compat,"read",side_effect=AssertionError("opened unproven game")):
            with self.assertRaisesRegex(ValueError,"prior evidence"):
                compat.audit(Path("/not-a-real-install"),b"{}",b"{}")

    def test_duplicate_keys_are_not_accepted(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            compat.strict(b'{"maps":{},"maps":{}}')

    def test_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"data").write_bytes(b"sentry")
            try:
                (root/"proxy").symlink_to("data")
            except OSError:
                self.skipTest("symlinks not allowed in this Windows test session")
            with self.assertRaisesRegex(ValueError,"symlink or reparse"):
                compat.read(root,"proxy")

    def test_source_graph_has_all_11_symbols_and_only_quarto_spawn(self):
        expected={"QUARTO","TERREO","VANIVILLE","R01","AQUACORDE","R02",
                  "FLORESTA","R03","SANTALUNE","CENTRO","GINASIO"}
        archive=compat.opening_layouts()
        self.assertEqual(set(archive),expected)
        self.assertEqual(sum(len(x["links"]) for x in archive.values()),20)
        self.assertEqual({n for n,x in archive.items() if x["new_game_spawn"] is not None},{"QUARTO"})

    def test_output_schema_describes_only_logical_identity(self):
        self.assertEqual(set(compat.ROLES),{"5","7"})
        self.assertEqual(len(compat.AUTOS),8)
        maps=compat.opening_layouts()
        self.assertEqual(sum(spec["kanto_map_role"]=="5" for spec in maps.values()),7)
        self.assertEqual(sum(spec["kanto_map_role"]=="7" for spec in maps.values()),4)


if __name__=="__main__":
    unittest.main()
