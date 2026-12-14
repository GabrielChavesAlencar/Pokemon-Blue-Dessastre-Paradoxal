from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.music import audit_poco_map_bgm as audit
from server.ruby_marshal import RubyObject


class PocoBgmAuditTests(TestCase):
    def test_inventory_checks_names_and_length_without_audio_files(self):
        with TemporaryDirectory() as root:
            f = Path(root) / "inventory.json"
            f.write_text('{"Kanto/Center.mp3":23,"empty.ogg":0,"readme.txt":3}', encoding="utf8")
            files = audit.inventory(f)
            self.assertEqual(files, {"Kanto/Center.mp3": 23, "empty.ogg": 0})
            self.assertEqual(audit.locate(files, "Kanto/Center.mp3", True), "present_exact")
            self.assertEqual(audit.locate(files, "Kanto/Center", False), "present_extension_candidate")
            self.assertEqual(audit.locate(files, "Kanto/center.mp3", True), "case_extension_or_empty_mismatch")
            self.assertEqual(audit.locate(files, "empty.ogg", True), "case_extension_or_empty_mismatch")
            for invalid in ('{"../file.mp3":23}', '{"x.ogg":-2}', '{"x.mp3":true}'):
                f.write_text(invalid, encoding="utf8")
                with self.assertRaises(ValueError):
                    audit.inventory(f)

    def test_compiled_darkness_is_semantically_distinct_from_missing_metadata(self):
        rows = {
            349: RubyObject("GameData::MapMetadata", {"@dark_map": False}),
            350: RubyObject("GameData::MapMetadata", {"@dark_map": True}),
            351: RubyObject("GameData::MapMetadata", {"@dark_map": True}),
        }
        with patch.object(audit, "loads", return_value=rows):
            meta = audit.map_metadata(b"compiled")
        index = {mid: RubyObject("RPG::MapInfo", {"@name": str(mid)}) for mid in (*rows, 352)}
        result = audit.audit(index, lambda *_: None, None, {}, {350: ("mute", "", 100)}, "fixture", metadata=meta)
        mapped = {row["id"]: row for row in result["maps"]}
        self.assertEqual(result["map_count"], 4)
        self.assertFalse(mapped[349]["compiled_metadata"]["dark_map"])
        self.assertTrue(mapped[350]["compiled_metadata"]["dark_map"])
        self.assertEqual(mapped[350]["result"], "explicit_mute_setting")
        self.assertTrue(mapped[351]["compiled_metadata"]["dark_map"])
        self.assertEqual(mapped[352]["result"], "map_body_not_available")
        self.assertIsNone(mapped[352]["compiled_metadata"])

    def test_dotted_cue_and_optional_night_keep_exact_overrides_strict(self):
        day = "Kanto/1-34. Mt. Moon"
        assets = {day + ".ogg": 92, day + "_n.wav": 48}
        self.assertEqual(audit.locate(assets, day, False), "present_extension_candidate")
        self.assertEqual(audit.locate(assets, day, True), "asset_missing")
        self.assertEqual(audit.locate(assets, day + ".ogg", True), "present_exact")
        index = {350: RubyObject("RPG::MapInfo", {"@name": "Rock Tunnel"})}
        with patch.object(audit, "stock", return_value={
            "autoplay": True, "track": day, "volume": 80
        }):
            for opt, expected in ((assets, "present_extension_candidate"),
                                  ({day + ".ogg": 92}, "asset_missing")):
                row = audit.audit(index, {"Data/Map350.rxdata": b"native"}.get, None,
                                  opt, {}, "fixture")["maps"][0]
                self.assertEqual(row["result"], "present_extension_candidate")
                self.assertEqual(row["optional_native_night"], {"cue": day + "_n", "state": expected})
            custom = audit.audit(index, {"Data/Map350.rxdata": b"native"}.get, None,
                                 assets, {350: ("custom", day + ".ogg", 82)}, "fixture")["maps"][0]
            self.assertEqual(custom["config_source"], "custom")
            self.assertNotIn("optional_native_night", custom)

    def test_noncanonical_map_copy_does_not_complete_inventory(self):
        index = {mid: RubyObject("RPG::MapInfo", {"@name": str(mid)}) for mid in (349, 350, 1099)}
        files = {"Data/Map0349.rxdata": b"alternate", "Data/Map350.rxdata": b"canonical",
                 "Data/Map0350.rxdata": b"alternate", "Data/Map1099.rxdata": b"canonical"}
        with patch.object(audit, "stock", return_value={}):
            report = audit.audit(index, files.get, None, {}, {}, "fixture")
        rows = {row["id"]: row for row in report["maps"]}
        self.assertFalse(rows[349]["map_body_in_input"])
        self.assertEqual(rows[349]["result"], "map_body_not_available")
        self.assertEqual(rows[349]["noncanonical_map_copy"], "Data/Map0349.rxdata")
        self.assertTrue(rows[350]["map_body_in_input"])
        self.assertTrue(rows[1099]["map_body_in_input"])
        self.assertIsNone(rows[1099]["noncanonical_map_copy"])
        self.assertEqual(report["map_bodies_available"], 2)
        self.assertEqual(report["noncanonical_map_copies"], 2)

    def test_foreign_manifest_refused(self):
        with self.assertRaisesRegex(ValueError, "verified preimage"):
            audit.stage(b"not the verified Android preimage")
