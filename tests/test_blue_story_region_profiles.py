import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.windows import region_profiles as profiles
from server.ruby_marshal import RubyObject


class RegionalProfilesTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name).resolve()
        self.game = self.project / "game"
        (self.game / "Data").mkdir(parents=True)

    def test_verified_johto_collision_defers_only_kanto(self):
        file = self.game / "Data/Map604.rxdata"
        file.write_bytes(b"synthetic Goldenrod")
        info = {604: RubyObject("RPG::MapInfo", {"@name": b"[Johto preview] Goldenrod City"})}
        (self.game / profiles.PROOF).write_text(json.dumps({"file_hashes": {
            "Data/Map604.rxdata": profiles.sha(file.read_bytes())}}), encoding="utf-8")
        (self.project / profiles.WORK).mkdir()
        with patch.object(profiles, "inventory", return_value=(info, {604: file})), \
             patch.object(profiles, "runtime_semantic_preview", return_value={"map_count": 100}), \
             patch.object(profiles, "install") as install:
            profiles.prepare_shared(self.project)
            install.assert_called_once_with(self.project, self.game, install_windows_editor=False, separate_kanto=True)
            status = profiles.json_file(self.project / profiles.WORK / "kanto-install-status.json")
            self.assertEqual(status["status"], "separate_profile_required")
            self.assertFalse(status["ready"])
            self.assertEqual(file.read_bytes(), b"synthetic Goldenrod")
            file.write_bytes(b"foreign map")
            self.assertFalse(profiles.johto_owns_kanto_slot(self.game))

    def test_no_proof_leaves_ordinary_collision_protection_enabled(self):
        with patch.object(profiles, "install") as install:
            profiles.prepare_shared(self.project)
            install.assert_called_once_with(self.project, self.game, install_windows_editor=False, separate_kanto=False)

    def test_local_mode_cannot_target_the_shared_installation(self):
        with patch.object(profiles, "install") as install:
            with self.assertRaisesRegex(ValueError, "pasta de perfil"):
                profiles.prepare_local(self.project, self.project, "kanto")
            install.assert_not_called()

    def test_profile_source_copy_includes_assets_needed_by_campaign_preparation(self):
        for relative in ("assets", "data", "scripts", "server", "site/assets", "site/public/data",
                         "site/public/assets/future-eevee", profiles.WORK):
            (self.project / relative).mkdir(parents=True, exist_ok=True)
        (self.project / profiles.WORK / "launcher-revision.txt").write_text("a" * 40, encoding="ascii")
        asset = Path("site/public/assets/future-eevee/sprites-atlas.png")
        (self.project / asset).write_bytes(b"fixture")
        target = profiles.profile_root(self.project, "kanto")
        profiles.sync_project(self.project, target)
        self.assertEqual((target / asset).read_bytes(), b"fixture")
        self.assertFalse((target / "game").exists())

    def test_profiles_use_distinct_save_names_and_repeat_without_rewriting(self):
        kanto, johto = (profiles.profile_root(self.project, region) for region in profiles.CHOICES)
        identities = []
        for target, region in ((kanto, "kanto"), (johto, "johto")):
            game = target / "game"
            game.mkdir(parents=True)
            config, ini = game / "mkxp.json", game / "Game.ini"
            config.write_text('{// original\n"windowTitle":"Decades"}', encoding="utf-8")
            ini.write_text("[Game]\nTitle=Decades\n", encoding="utf-8")
            profiles.configure_game(target, region)
            identities.append(profiles.json_file(config)["dataPathApp"])
            signature = (config.stat().st_mtime_ns, ini.stat().st_mtime_ns)
            profiles.configure_game(target, region)
            self.assertEqual(signature, (config.stat().st_mtime_ns, ini.stat().st_mtime_ns))
        self.assertNotEqual(*identities)
        self.assertFalse((self.game / "mkxp.json").exists())
