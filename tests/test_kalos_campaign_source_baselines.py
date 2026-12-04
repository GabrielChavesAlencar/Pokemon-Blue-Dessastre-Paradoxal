from copy import deepcopy
from inspect import signature
import json
from pathlib import Path
import sys
import unittest

from qa.kalos_campaign import audit_source_baselines as p

RECIPE = Path(sys.argv.pop())
LEDGER = Path(sys.argv.pop())

class BaselineRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = p.rows_from(LEDGER.read_bytes())
        cls.layouts = p.opening_layouts(**dict.fromkeys(signature(p.opening_layouts).parameters, True))
        cls.bindings = list(p.event_binding_sources())
        cls.kanto = json.loads(RECIPE.read_bytes())
        cls.win = json.loads((p.PROJECT / "qa/kalos_fossil_windows/windows_sources.json").read_bytes())

    def test_green_source_ownership_and_donor_metadata(self):
        e = p.events(self.rows, self.layouts, self.bindings)
        d = p.donors(self.win, self.kanto)
        self.assertGreater(e["rows"], 50)
        self.assertEqual(e["declaration_tables"], len(p.BINDERS))
        self.assertEqual(d["declared_members"], 19)
        self.assertIn("no_assets_loaded", d["scope"])

    def change_first(self, transform):
        bindings = deepcopy(self.bindings)
        unit, table, methods = bindings[0]
        area = next(iter(table))
        row, *others = table[area]
        table[area] = (transform(row, area), *others)
        return bindings

    def test_invalid_callback_or_reserved_portal_does_not_satisfy_event_baseline(self):
        with self.assertRaisesRegex(ValueError, "No real callback"):
            p.events(self.rows, self.layouts, self.change_first(lambda r, _: (*r[:3], "invented_callback")))
        with self.assertRaisesRegex(ValueError, "reserved authored event ID"):
            p.events(self.rows, self.layouts, self.change_first(lambda r, _: (3, *r[1:])))

    def test_foreign_map_or_duplicate_id_does_not_grant_event_ownership(self):
        wrong = deepcopy(self.bindings)
        wrong[0][1]["FOREIGN_MAP"] = next(iter(wrong[0][1].values()))
        with self.assertRaisesRegex(ValueError, "outside Kalos"):
            p.events(self.rows, self.layouts, wrong)
        wrong = deepcopy(self.bindings)
        area = next(iter(wrong[0][1]))
        wrong[0][1][area] += wrong[0][1][area]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            p.events(self.rows, self.layouts, wrong)

    def test_generated_league_dispatch_follows_real_shared_attempt_runtime(self):
        source = p.PROJECT / "scripts/regions/kalos_league_wings.py"
        self.assertEqual(p.dispatch_module(source.read_text(encoding="utf-8")), "BlueKalosLeagueEntry")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            p.dispatch_module('event_page(script=f"BlueKalosFake.{callback}")\n' +
                              'event_page(script=f"BlueKalosOther.{callback}")\n')

    def test_changed_pin_or_removed_license_cannot_qualify_as_official_donor(self):
        altered = deepcopy(self.kanto)
        altered["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "provenance pin"):
            p.donors(self.win, altered)
        altered = deepcopy(self.kanto)
        altered["policy"] = "redistribute anything"
        with self.assertRaisesRegex(ValueError, "usage policy"):
            p.donors(self.win, altered)

    def test_executable_or_path_outside_donor_scope_is_blocked(self):
        for relative in ("Game.exe", "Graphics/Tilesets/../external.png", "Data/PluginScripts.rxdata"):
            altered = deepcopy(self.win)
            altered["author_files"][relative] = [100, "a" * 64]
            with self.subTest(relative=relative), self.assertRaises(ValueError):
                p.donors(altered, self.kanto)

if __name__ == "__main__":
    unittest.main()
