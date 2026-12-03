"""No game data, personal directories, network, or hidden release side effects."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from deployment import manifest_for, own, publish, read_state, rollback, wire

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
    print("MAPID_SETUP_DEPLOYMENT_TRANSACTION_MODELS_OK tests=7 game_installed=0")
