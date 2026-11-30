"""F2: only non-preview compiled maps, real regional BGM and safe fallbacks."""
from __future__ import annotations

import json
from pathlib import Path
import unittest
from test_kanto_music_phase1 import KantoMusicPhaseOneTests
from scripts.music import compile_kanto_music as compiler


class PhaseTwoMusicTests(KantoMusicPhaseOneTests):
    """Reuse the 152-map synthetic pilot without copyrighted audio recordings."""

    def test_phase2_has_only_approved_maps_and_exact_required_tracks(self):
        enabled = [row for row in self.rules["maps"] if row["enabled"]]
        disabled = {row["map"] for row in self.rules["maps"] if not row["enabled"]}
        self.assertGreaterEqual(self.rules["phase"], 2)
        self.assertEqual(len(enabled), 89)
        self.assertEqual(disabled, {"SILPH_LOBBY"})
        self.assertEqual(compiler.phase2_track_numbers(self.project),
                         {6, 8, 13, 15, 17, 21, 25, 32, 34, 35, 36, 37, 40,
                          47, 48, 50, 52, 55, 56})
        self.assertEqual(sum(x["enabled"] for x in self.rules["battles"]), 8)
        self.assertEqual(sum(x["enabled"] for x in self.rules["events"]),6)
        self.assertEqual(sum(x["enabled"] for x in self.rules["scenes"]), 5)

    def test_real_compiled_ids_emit_89_maps_2_vehicles_no_decades(self):
        for number in compiler.phase2_track_numbers(self.project):
            self.add_music(number)
        content, report = self.compile()
        lines = content.decode().splitlines()
        maps = [row.split("\t") for row in lines if row.startswith("MAP\t")]
        modes = [row.split("\t") for row in lines if row.startswith("TRANSPORT\t")]
        self.assertEqual(len(maps), 89)
        self.assertEqual(len(modes), 2)
        self.assertEqual(report["active_map_bindings"], 89)
        self.assertEqual(report["active_transport_bindings"], 2)
        self.assertEqual(report["active_battle_bindings"], 0)
        # This fixture installs only 19 F2 tracks. Missing F3 tracks must
        # remain non-binding while F2 MAP and TRANSPORT still compile.
        self.assertEqual(len(report["missing_audio"]),19)
        self.assertTrue(all(name.startswith(("Kanto/", "ME/Kanto/")) for name in report["missing_audio"]))
        self.assertEqual({row[1] for row in modes}, {"bicycle", "surf"})
        self.assertTrue(all(int(row[1]) >= 705 for row in maps))
        self.assertFalse(any(row.startswith("BATTLE\t") for row in lines))
        self.assertEqual(report["real_map_ids"]["PALLET_TOWN"], 705)
        self.assertIn(["MAP", "705", "Kanto/1-06. Pallet Town.mp3", "100", "100"],maps)
        forbidden = {report["real_map_ids"][s] for s in ("SILPH_LOBBY",)}
        self.assertTrue(forbidden.isdisjoint({int(row[1]) for row in maps}))
        self.assertIn(["MAP", str(report["real_map_ids"]["ROUTE_4"]),
                       "Kanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3", "100", "100"], maps)
        self.assertIn(["MAP", str(report["real_map_ids"]["CERULEAN_CITY"]),
                       "Kanto/1-50. Fuchsia City.mp3", "100", "100"], maps)
        self.assertIn(["TRANSPORT", "bicycle",
                       "Kanto/1-37. Cycling.mp3", "100", "100"], modes)
        self.assertIn(["TRANSPORT", "surf",
                       "Kanto/1-52. Surfing.mp3", "100", "100"], modes)

    def test_underground_corridor_changes_only_five_scoped_map_bindings(self):
        # Use the active source catalog, not the historical phase fixture.
        source = self.read("data/regions/kanto-source.json")
        root = Path(__file__).resolve().parents[1]
        active_source = (root / "data/regions/kanto-source.json").read_bytes()
        (self.project / "data/regions/kanto-source.json").write_bytes(active_source)
        added = set(json.loads(active_source)["maps"]) - set(source["maps"])
        for sid in added:
            self.mapping[sid] = int(sid) + 700
            (self.game / "Data" / f"Map{self.mapping[sid]:03d}.rxdata").write_bytes(b"map")
        self.pilot.write_text(json.dumps({"maps": self.mapping}), encoding="utf8")
        self.rules = json.loads((root / "data/kanto-music-rules.json").read_bytes())
        self.write_rules()
        for number in (13, 15, 32, 50):
            self.add_music(number)
        result, report = self.compile()
        names = {item["number"]: item["filename"] for item in self.catalog["files"]}
        expected = {
            "ROUTE_5": 32, "ROUTE_6": 32, "UNDERGROUND_TUNNEL": 13,
            "UNDERGROUND_NORTH": 15, "UNDERGROUND_SOUTH": 15,
        }
        new_lines = result.decode().splitlines()
        def binding(symbol, track):
            return f"MAP\t{report['real_map_ids'][symbol]}\tKanto/{names[track]}\t100\t100"

        added_bindings = {binding(symbol, track) for symbol, track in expected.items()}
        for symbol, track in expected.items():
            self.assertIn(f"SCOPE\t{report['real_map_ids'][symbol]}\t{symbol}\t0", new_lines)
            self.assertEqual(new_lines.count(binding(symbol, track)), 1)
        self.assertIn(binding("DAY_CARE", 50), new_lines)
        self.rules["maps"] = [row for row in self.rules["maps"] if row["map"] not in expected]
        self.write_rules()
        before, _ = self.compile()
        self.assertEqual([row for row in new_lines[1:] if row not in added_bindings],
                         before.decode().splitlines()[1:])

    def test_missing_file_uses_original_map_audio_instead_of_fake_binding(self):
        for number in compiler.phase2_track_numbers(self.project):
            self.add_music(number)
        pallet = self.game / next(item["game_path"] for item in
                                  self.catalog["files"] if item["number"] == 6)
        pallet.unlink()
        content, report = self.compile()
        self.assertEqual(report["active_map_bindings"], 88)
        self.assertEqual(report["active_transport_bindings"], 2)
        self.assertFalse(any(row.startswith("MAP\t705\t") for row in
                             content.decode().splitlines()))
        self.assertIn("Kanto/1-06. Pallet Town.mp3",report["missing_audio"])

    def test_preview_remains_excluded_even_if_enabled_and_mp3_exists(self):
        for number in compiler.phase2_track_numbers(self.project):
            self.add_music(number)
        row=next(row for row in self.rules["maps"] if row["map"]=="SILPH_LOBBY")
        row["enabled"]=True
        self.write_rules()
        content, report=self.compile()
        self.assertEqual(report["active_map_bindings"],89)
        self.assertIn("SILPH_LOBBY",report["preview_skipped"])
        self.assertFalse(any(row.startswith(f"MAP\t{self.mapping['177']}\t") for
                             row in content.decode().splitlines()))

    def test_compiler_does_not_include_music_that_was_not_approved(self):
        for number in compiler.phase2_track_numbers(self.project):
            self.add_music(number)
        generated,_=self.compile()
        self.assertIn(f"MAP\t{self.mapping['32']}\tKanto/1-32.", generated.decode())
        self.assertNotIn("Kanto/1-38.",generated.decode())
        self.assertNotIn("Kanto/1-59.",generated.decode())


if __name__=="__main__":
    unittest.main()
