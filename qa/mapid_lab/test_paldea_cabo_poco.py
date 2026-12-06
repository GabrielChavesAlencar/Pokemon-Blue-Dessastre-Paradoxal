"""Local/static tests. Set BLUE_PALDEA_FRLG_ROOT to add exact official-palette coverage."""
import copy
import os
from pathlib import Path
import unittest

import paldea_cabo_poco as pilot


class CaboPoco(unittest.TestCase):
    def setUp(self):
        self.spec = pilot.json_read(pilot.HERE / "paldea_cabo_poco_layout.json")
        self.registry = pilot.json_read(pilot.HERE / "extended_registry.json")
        self.candidate = pilot.json_read(pilot.HERE / "paldea_lab_candidate.json")

    def test_registry_and_candidate_must_agree(self):
        pilot.own_slot(self.registry, self.candidate)
        copy_ = copy.deepcopy(self.candidate)
        copy_["maps"][0]["state"] = "playable"
        with self.assertRaisesRegex(ValueError, "existing C01 plan"):
            pilot.own_slot(self.registry, copy_)

    def test_intruding_map_id_is_rejected(self):
        copy_ = copy.deepcopy(self.registry)
        copy_["maps"]["paldea:sv:collision"] = copy_["maps"][pilot.KEY].copy()
        with self.assertRaisesRegex(ValueError, "duplicate MapID 8000"):
            pilot.own_slot(copy_, self.candidate)

    def test_layout_has_only_the_two_authored_facades_and_two_stairs(self):
        layout = pilot.layout(self.spec)
        roles = [v["pattern"] for v in self.spec["stamps"]]
        self.assertEqual(roles.count("player_home"), 1)
        self.assertEqual(roles.count("nemona_home"), 1)
        self.assertEqual(roles.count("steps_three"), 2)
        self.assertNotIn("npc_home", roles)
        self.assertGreater(layout[0].count(96), 180)
        self.assertEqual(len(layout), 3)
        self.assertTrue(all(len(row) == 46 * 34 for row in layout))
        bad = copy.deepcopy(self.spec)
        bad["stamps"].append(copy.deepcopy(bad["stamps"][0]))
        with self.assertRaisesRegex(ValueError, "overlaps another feature"):
            pilot.layout(bad)

    def test_native_map_serialization_is_deterministic_without_active_transfers(self):
        layout = pilot.layout(self.spec)
        raw = pilot.pack(self.spec, 1, layout)
        self.assertEqual(raw, pilot.pack(self.spec, 1, layout))
        m = pilot.loads(raw)
        self.assertEqual(m.name, "RPG::Map")
        self.assertEqual(m.attrs["@tileset_id"], 1)
        self.assertEqual(m.attrs["@events"], {})
        self.assertEqual(m.attrs["@encounter_list"], [])
        self.assertFalse(m.attrs["@autoplay_bgm"])
        self.assertFalse(m.attrs["@autoplay_bgs"])

    @unittest.skipUnless(os.environ.get("BLUE_PALDEA_FRLG_ROOT"), "no authorized official FRLG extraction")
    def test_official_palette_and_source_index_round_trip(self):
        source = Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve()
        files, receipt = pilot.stage_payload(lambda rel: pilot.read(source, rel), "source",
                                            self.spec, self.registry, self.candidate)
        self.assertEqual(set(files), {"Data/Map8000.rxdata", "Data/MapInfos.rxdata"})
        self.assertEqual(receipt["walkable_from_spawn"], 854)
        self.assertEqual(receipt["map_sha256"],
                         "8c8f81cda80ab6dd6745c2317bc314873ecc0cacbf7725da2c7926f58a6f79ed")
        self.assertFalse(receipt["native_gameplay_tested"])
        self.assertFalse(receipt["assets_copied"])


if __name__ == "__main__":
    unittest.main()
