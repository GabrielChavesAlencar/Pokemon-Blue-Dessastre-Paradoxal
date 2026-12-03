"""No game data, personal directories, network, or hidden release side effects."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import install_prepared

from deployment import lock, manifest_for, own, publish, read_state, rollback, wire

A="a"*40
B="b"*40


class Deployment(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.parent=Path(self.tmp.name)
        self.root=self.parent/"BlueMapIDLabDeployment"
        self.state=self.root/"state.json"
        self.story=self.parent/"Blue-Story"
        self.story.mkdir()
        self.save=self.story/"File A.rxdata"
        self.save.write_bytes(b"unrelated sentinel")

    def tearDown(self):
        self.assertEqual(self.save.read_bytes(),b"unrelated sentinel")

    def candidate(self, rev, tag):
        root=own(self.root)
        dest=root/"incoming"/rev
        (dest/"runtime/Data").mkdir(parents=True)
        (dest/"runtime/Game.exe").write_bytes(b"synthetic, not executable: "+tag)
        (dest/"runtime/Data/MapInfos.rxdata").write_bytes(b"fixture map index")
        (dest/"runtime/Data/Tilesets.rxdata").write_bytes(b"fixture palettes")
        art=dest/"runtime/Graphics/UI/Save"
        art.mkdir(parents=True)
        (art/"bg.png").write_bytes(b"fixture save-menu art")
        raw=wire(manifest_for(dest,rev))
        (dest/"manifest.json").write_bytes(raw)
        return dest, sha256(raw).hexdigest()

    def test_clean_then_same_build_is_byte_stable(self):
        candidate,pin=self.candidate(A,b"first")
        self.assertEqual(publish(self.root,A,pin),"installed")
        self.assertFalse(candidate.exists())
        before=self.state.read_bytes()
        self.assertEqual(read_state(self.root)["current"]["revision"],A)
        self.assertEqual(publish(self.root,A,pin),"unchanged")
        self.assertEqual(self.state.read_bytes(),before)
        self.assertEqual(list((self.root/"versions").iterdir()),[self.root/"versions"/A])

    def test_valid_update_and_rollback_without_editing_older_files(self):
        _,old=self.candidate(A,b"first")
        publish(self.root,A,old)
        runtime=self.root/"versions"/A/"runtime/Game.exe"
        before=runtime.read_bytes()
        _,new=self.candidate(B,b"second")
        self.assertEqual(publish(self.root,B,new),"updated")
        self.assertEqual(read_state(self.root)["current"]["revision"],B)
        self.assertEqual(rollback(self.root),A)
        self.assertEqual(runtime.read_bytes(),before)
        self.assertEqual(read_state(self.root)["previous"]["revision"],B)

    def test_candidate_tampering_or_wrong_pin_is_refused_before_switch(self):
        _,old=self.candidate(A,b"first")
        publish(self.root,A,old)
        before=self.state.read_bytes()
        candidate,new=self.candidate(B,b"second")
        with self.assertRaisesRegex(ValueError,"pin differs"):
            publish(self.root,B,"0"*64)
        (candidate/"runtime/Game.exe").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"files differ"):
            publish(self.root,B,new)
        self.assertEqual(self.state.read_bytes(),before)
        self.assertFalse((self.root/"versions"/B).exists())

    def test_interruption_before_pointer_keeps_prior_version_and_reuses_verified_files(self):
        _,old=self.candidate(A,b"first")
        publish(self.root,A,old)
        before=self.state.read_bytes()
        candidate,new=self.candidate(B,b"second")
        for point in ("before_move","after_move","before_pointer"):
            def interrupt(at):
                if at==point:
                    raise InterruptedError(at)
            with self.assertRaises(InterruptedError):
                publish(self.root,B,new,interrupt)
            self.assertEqual(self.state.read_bytes(),before)
        self.assertFalse(candidate.exists())
        self.assertEqual(publish(self.root,B,new),"updated")

    def test_refuses_existing_unowned_root_and_legacy_location(self):
        self.root.mkdir()
        with self.assertRaisesRegex(ValueError,"does not belong"):
            own(self.root)
        with self.assertRaisesRegex(ValueError,"unexpected deployment"):
            own(self.story/"BlueMapIDLabDeployment")
        self.assertEqual(list(self.root.iterdir()),[])

    def test_private_save_or_malformed_path_is_never_published(self):
        folder,pin=self.candidate(A,b"first")
        save=folder/"runtime/File B.rxdata"
        save.write_bytes(b"not allowed")
        with self.assertRaisesRegex(ValueError,"save"):
            publish(self.root,A,pin)
        save.unlink()
        (folder/"runtime/Graphics/UI/Save/slot.sav").write_bytes(b"not allowed")
        with self.assertRaisesRegex(ValueError,"save"):
            publish(self.root,A,pin)
        self.assertFalse(self.state.exists())
        with self.assertRaisesRegex(ValueError,"invalid runtime version"):
            publish(self.root,"../Blue-Story",pin)

    def prepared_game(self):
        project = self.parent.resolve() / "recipe-fixture"
        game = project / ".blue-work/kanto-mapid-reindexed-182"
        (game / "Data").mkdir(parents=True)
        (game / "Game.exe").write_bytes(b"new recipe fixture")
        (game / "Data/MapInfos.rxdata").write_bytes(b"new map index")
        (game / "Data/Tilesets.rxdata").write_bytes(b"new palettes")
        override = patch.object(install_prepared, "ROOT", project)
        override.start()
        self.addCleanup(override.stop)
        return game

    def test_resume_preserves_manifestless_staging_and_verified_previous_version(self):
        _, pin = self.candidate(A, b"old active")
        publish(self.root, A, pin)
        old_version = self.root / "versions" / A / "runtime/Game.exe"
        original = old_version.read_bytes()
        incoming = self.root / "incoming" / B
        (incoming / "runtime").mkdir(parents=True)
        (incoming / "runtime/Game.exe").write_bytes(b"unverified interrupted bytes")
        game = self.prepared_game()

        final, outcome = install_prepared.install_built(game, self.root, B)

        self.assertEqual(outcome, "updated")
        self.assertEqual((final / "Game.exe").read_bytes(), b"new recipe fixture")
        self.assertEqual(old_version.read_bytes(), original)
        self.assertEqual(read_state(self.root)["previous"]["revision"], A)
        self.assertEqual(read_state(self.root)["current"]["revision"], B)
        self.assertFalse(incoming.exists())
        retained, = (self.root / "incoming").glob("retained-*")
        self.assertEqual((retained / "staging/runtime/Game.exe").read_bytes(),
                         b"unverified interrupted bytes")
        self.assertFalse((retained / "staging/manifest.json").exists())
        before = self.state.read_bytes()
        self.assertEqual(install_prepared.install_built(game, self.root, B),
                         (final, "unchanged"))
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(list((self.root / "incoming").glob("retained-*")), [retained])

    def interrupt_publish(self):
        _, pin = self.candidate(A, b"previous")
        publish(self.root, A, pin)
        game = self.prepared_game()
        before = self.state.read_bytes()
        write_atomic = install_prepared.d.atomic

        def fail_switch(path, content):
            if path == self.state:
                raise PermissionError("locked active state")
            write_atomic(path, content)

        with patch("install_prepared.d.atomic", side_effect=fail_switch):
            with self.assertRaisesRegex(PermissionError, "locked active state"):
                install_prepared.install_built(game, self.root, B)
        self.assertEqual(self.state.read_bytes(), before)
        return self.root / "versions" / B, before

    def test_resume_uses_pinned_candidate_after_failed_switch(self):
        folder, _ = self.interrupt_publish()
        game = folder / "runtime/Game.exe"
        stamp = game.stat().st_mtime_ns
        self.assertTrue(install_prepared.recover_built(self.root, B))
        self.assertEqual(game.stat().st_mtime_ns, stamp)
        self.assertEqual(read_state(self.root)["current"]["revision"], B)
        self.assertEqual(read_state(self.root)["previous"]["revision"], A)
        self.assertFalse(install_prepared.recover_built(self.root, B))

    def test_resume_refuses_tampered_candidate_without_switching(self):
        folder, before = self.interrupt_publish()
        (folder / "runtime/Game.exe").write_bytes(b"tampered staged candidate")
        with self.assertRaisesRegex(ValueError, "runtime files differ"):
            install_prepared.recover_built(self.root, B)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertTrue((self.root / ("pending-" + B + ".json")).exists())

    def test_first_install_recovers_without_adopting_old_bytes(self):
        incoming = own(self.root) / "incoming" / A
        (incoming / "runtime").mkdir(parents=True)
        (incoming / "runtime/Game.exe").write_bytes(b"unverified interrupted bytes")
        self.assertIsNone(read_state(self.root))

        final, outcome = install_prepared.install_built(self.prepared_game(), self.root, A)

        self.assertEqual(outcome, "installed")
        self.assertIsNone(read_state(self.root)["previous"])
        self.assertEqual((final / "Game.exe").read_bytes(), b"new recipe fixture")
        retained, = incoming.parent.glob("retained-*")
        self.assertEqual((retained / "staging/runtime/Game.exe").read_bytes(),
                         b"unverified interrupted bytes")

    def test_resume_refuses_unowned_root_and_foreign_incoming_without_moving_game(self):
        game = self.prepared_game()
        self.root.mkdir()
        with self.assertRaisesRegex(ValueError, "does not belong"):
            install_prepared.install_built(game, self.root, A)
        self.assertTrue((game / "Game.exe").is_file())
        self.root.rmdir()

        incoming = own(self.root) / "incoming" / A
        incoming.write_bytes(b"foreign file")
        with self.assertRaisesRegex(ValueError, "unexpected existing staging"):
            install_prepared.install_built(game, self.root, A)
        self.assertEqual(incoming.read_bytes(), b"foreign file")
        self.assertTrue((game / "Game.exe").is_file())
        self.assertFalse(self.state.exists())
        self.assertEqual(list(incoming.parent.iterdir()), [incoming])

    def test_resume_respects_transaction_lock_and_refuses_incomplete_fresh_game(self):
        root = own(self.root)
        incoming = root / "incoming" / A
        incoming.mkdir()
        game = self.prepared_game()
        legacy_lock = root / "transaction.lock"
        legacy_lock.mkdir()
        with self.assertRaisesRegex(ValueError, "legacy or invalid deployment lock"):
            install_prepared.install_built(game, root, A)
        self.assertTrue(legacy_lock.is_dir())
        legacy_lock.rmdir()
        with lock(root):
            with self.assertRaisesRegex(ValueError, "could not acquire deployment lock"):
                install_prepared.install_built(game, root, A)
        self.assertEqual(list(incoming.parent.iterdir()), [incoming])
        self.assertTrue((game / "Game.exe").is_file())

        (game / "Data/Tilesets.rxdata").unlink()
        with self.assertRaisesRegex(ValueError, "essential runtime files missing"):
            install_prepared.install_built(game, root, A)
        self.assertEqual(list(incoming.parent.iterdir()), [incoming])
        self.assertFalse(self.state.exists())

    def test_process_exit_during_staging_releases_lock_for_next_build(self):
        worker = """
import os
import sys
from pathlib import Path
from deployment import lock, own
root = own(Path(sys.argv[1]))
with lock(root):
    runtime = root / "incoming" / sys.argv[2] / "runtime"
    runtime.mkdir(parents=True)
    (runtime / "Game.exe").write_bytes(b"interrupted worker")
    os._exit(77)
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", worker, str(self.root), A],
            cwd=Path(__file__).resolve().parent, capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 77, result.stderr.decode(errors="replace"))
        self.assertIsNone(read_state(self.root))
        self.assertTrue((self.root / "transaction.lock").is_file())
        final, outcome = install_prepared.install_built(self.prepared_game(), self.root, A)
        self.assertEqual(outcome, "installed")
        self.assertEqual((final / "Game.exe").read_bytes(), b"new recipe fixture")
        retained, = (self.root / "incoming").glob("retained-*")
        self.assertEqual((retained / "staging/runtime/Game.exe").read_bytes(),
                         b"interrupted worker")

    def test_rollback_refuses_corrupted_previous_version(self):
        _,old=self.candidate(A,b"first")
        publish(self.root,A,old)
        _,new=self.candidate(B,b"second")
        publish(self.root,B,new)
        before=self.state.read_bytes()
        (self.root/"versions"/A/"runtime/Game.exe").write_bytes(b"corruption")
        with self.assertRaisesRegex(ValueError,"files differ"):
            rollback(self.root)
        self.assertEqual(self.state.read_bytes(),before)


if __name__=="__main__":
    result=main(exit=False,verbosity=2).result
    if not result.wasSuccessful():
        raise SystemExit(1)
    print(f"MAPID_SETUP_DEPLOYMENT_TRANSACTION_MODELS_OK tests={result.testsRun} game_installed=0")
