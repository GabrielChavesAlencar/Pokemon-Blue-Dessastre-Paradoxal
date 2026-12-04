"""J03 exception/rollback matrix for the Johto-only preview transaction.

Every file is a temporary sentinel (even the profile path); no game, native
map, save data, or installer is run. Existing shared code is exercised intact.
"""
from __future__ import annotations

import tempfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
import johto_main_preview as preview


BASE = {
    "Data/MapInfos.rxdata": b"draft:index",
    "Data/Tilesets.rxdata": b"draft:palette",
    "PBS/map_connections.txt": b"draft:connections",
    "Data/Map131.rxdata": b"foreign-region:safe",
    "Data/Map800.rxdata": b"hoenn:safe",
    "Profiles/FixtureOnly.bin": b"not-a-save:do-not-touch",
    "Game.exe": b"fixture-not-an-executable",
}
PAYLOAD = {
    "Data/MapInfos.rxdata": b"next:index",
    "Data/Tilesets.rxdata": b"next:palette",
    "PBS/map_connections.txt": b"next:connections",
    "Data/Map600.rxdata": b"fixture:map600",
    "Data/Map601.rxdata": b"fixture:map601",
    "Plugins/JohtoFixture/Placeholder.rb": b"# fixture, never loaded",
    preview.PROOF: b'{"status":"EXPERIMENTAL_PRIVATE_UNVERIFIED"}',
    preview.READY: b"BLUE_JOHTO_PRIVATE_PREVIEW_V1",
}


def make(root):
    game = root / "fixture-only"
    for path, raw in BASE.items():
        p = game / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
    return game


def snapshot(game):
    return {p.relative_to(game).as_posix(): p.read_bytes() for p in game.rglob("*") if p.is_file()}


class JohtoJ03RollbackMatrix(unittest.TestCase):
    def test_failure_before_every_atomic_swap_including_ready_rolls_back(self):
        for failure_index, label in enumerate(PAYLOAD, 1):
            with self.subTest(failure_index=failure_index, label=label), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                game = make(root)
                attempts = []
                real_replace = preview.os.replace

                def replace(source, target):
                    attempts.append(target.relative_to(game).as_posix())
                    if len(attempts) == failure_index:
                        raise OSError("controlled pre-swap exception")
                    return real_replace(source, target)

                with patch.object(preview, "build_overlay", return_value=(dict(PAYLOAD), {})), \
                        patch.object(preview.os, "replace", side_effect=replace):
                    with self.assertRaisesRegex(OSError, "^controlled pre-swap exception$"):
                        preview.install(game, root / "nonexistent-fixture-input", root, apply=True)
                self.assertEqual(attempts, list(PAYLOAD)[:failure_index])
                self.assertEqual(snapshot(game), BASE)
                self.assertFalse((game / preview.READY).exists())
                self.assertFalse((game / preview.PROOF).exists())
                self.assertEqual(list(game.rglob("*.blue-johto-tmp")), [])
                backups = list((root / ".blue-backups").glob("johto-preview-*"))
                self.assertEqual(len(backups), 1)
                for rel in preview.INSTALL_SHARED_DESTINATIONS:
                    self.assertEqual((backups[0] / rel).read_bytes(), BASE[rel])

    def test_shared_revision_drift_after_planner_does_not_prepare_writes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            game = make(root)
            update = b"other-writer:shared-index"

            def concurrent_plan(_game, _bundle, _root):
                (game / "Data/MapInfos.rxdata").write_bytes(update)
                return dict(PAYLOAD), {}

            with patch.object(preview, "build_overlay", side_effect=concurrent_plan), \
                    patch.object(preview.os, "replace") as replacement:
                with self.assertRaisesRegex(ValueError, "Dados compartilhados mudaram"):
                    preview.install(game, root / "nonexistent-fixture-input", root, apply=True)
                replacement.assert_not_called()
            self.assertEqual(snapshot(game), {**BASE, "Data/MapInfos.rxdata": update})
            self.assertFalse((root / ".blue-backups").exists())

    def test_concurrent_update_preserved_and_no_ready_marker_when_rollback_is_partial(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            game = make(root)
            altered = "Data/MapInfos.rxdata"
            update = b"other-writer:keep-this"
            real = preview.os.replace

            def drift_after_proof(source, target):
                result = real(source, target)
                if target == game / preview.PROOF:
                    (game / altered).write_bytes(update)
                return result

            with patch.object(preview, "build_overlay", return_value=(dict(PAYLOAD), {})), \
                    patch.object(preview.os, "replace", side_effect=drift_after_proof):
                with self.assertRaisesRegex(OSError, "Rollback Johto incompleto.*Data/MapInfos"):
                    preview.install(game, root / "nonexistent-fixture-input", root, apply=True)
            self.assertEqual(snapshot(game), {**BASE, altered: update})
            self.assertFalse((game / preview.READY).exists())
            self.assertFalse((game / preview.PROOF).exists())
            backups = list((root / ".blue-backups").glob("johto-preview-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / altered).read_bytes(), BASE[altered])

    def test_second_apply_is_refused_without_new_game_files_or_duplicate_content(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            game = make(root)
            with patch.object(preview, "build_overlay", return_value=(dict(PAYLOAD), {})):
                a = preview.install(game, root / "nonexistent-fixture-input", root, apply=True)
                self.assertEqual(a["status"], "EXPERIMENTAL_INSTALLED_NOT_NATIVE_TESTED")
                sealed = snapshot(game)
                with self.assertRaisesRegex(ValueError, "Destino Johto existente, não sobrescrever"):
                    preview.install(game, root / "nonexistent-fixture-input", root, apply=True)
                self.assertEqual(snapshot(game), sealed)
            # Safe refusal is not proof of a real idempotent installed upgrade.
            self.assertEqual(sealed, {**BASE, **PAYLOAD})


if __name__ == "__main__":
    unittest.main()
