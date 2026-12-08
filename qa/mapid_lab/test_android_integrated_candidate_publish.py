"""Synthetic transport and crash/resume proof for the separate Linux QA copy."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import unittest

from qa.mapid_lab import android_integrated_candidate_publish as cp
from qa.mapid_lab import android_integrated_hoenn_candidate as hc
from qa.mapid_lab import test_android_integrated_candidate_plan as original


class ManualCandidatePublish(unittest.TestCase):
    def setUp(self):
        setup = original.CandidatePlan()
        self.addCleanup(setup.doCleanups)
        setup.setUp()
        self.p = p = setup.p
        self.shared = p.base.space/"Download"
        self.shared.mkdir()
        self.state = p.base.space/"manual-journal"
        self.state.mkdir(mode=0o700)
        # Rehome the owned synthetic workshop into the synthetic shared directory.
        root = self.shared/p.base.root.name
        p.base.root.rename(root)
        p.base.root = root
        self.dest = self.shared/setup.final.name

    def publish(self, checkpoint=None, *, progress=False):
        p = self.p
        return cp.publish_candidate(Path(__file__).resolve().parents[2],p.base.root,self.shared,self.state,
                  expected_source=p.base.source,expected_owner=p.base.owner,expected_transport=p.transport,
                  expected_output=p.base.output,hoenn_preimages={},original_archive=p.original,
                  ordinary_archive=p.ordinary,show_progress=progress,_checkpoint=checkpoint)

    def test_streams_existing_workshop_no_stable_install_and_ready_last(self):
        seen=[]
        result=self.publish(lambda name, size: seen.append(name))
        self.assertGreater(result["bytes_appended"],0)
        self.assertEqual(seen[-2:],["Game.exe",hc.READY])
        self.assertFalse(result["native_play_verified"] or result["stable_installed"])
        self.assertEqual(result["entrypoint"],self.dest/"Game.exe")
        self.assertEqual(self.p.stable_save.read_bytes(),b"disposable stable save")
        self.assertEqual((self.p.base.root/self.p.base.save).read_bytes(),b"disposable save sentinel only")
        self.assertFalse((self.dest/self.p.base.save).exists())
        self.assertEqual(self.publish()["bytes_appended"],0)

    def test_resume_after_interruption_and_refuse_foreign_destination(self):
        self.dest.mkdir()
        (self.dest/"outside.txt").write_bytes(b"don't adopt")
        with self.assertRaises(FileExistsError):
            self.publish()
        self.assertEqual((self.dest/"outside.txt").read_bytes(),b"don't adopt")
        (self.dest/"outside.txt").unlink()
        self.dest.rmdir()
        def stop(name,count):
            if name=="Audio/BGM/Fixture.ogg":
                raise InterruptedError("synthetic stop")
        with self.assertRaisesRegex(InterruptedError,"synthetic stop"):
            self.publish(stop)
        self.assertFalse((self.dest/hc.READY).exists())
        self.assertGreater(self.publish()["bytes_appended"],0)
        self.assertTrue((self.dest/hc.READY).is_file())

    def test_progress_distinguishes_planning_copy_and_resume(self):
        log = StringIO()
        with redirect_stdout(log):
            self.assertGreater(self.publish(progress=True)["bytes_appended"], 0)
        first = log.getvalue()
        self.assertGreaterEqual(first.find("Verificando o recibo do JoiPlay"), 0)
        self.assertGreater(first.find("Montando a edição de teste"), first.find("Verificando o recibo"))
        self.assertTrue((self.dest/hc.READY).is_file())
        log = StringIO()
        with redirect_stdout(log):
            self.assertEqual(self.publish(progress=True)["bytes_appended"], 0)
        self.assertIn("arquivos da cópia anterior", log.getvalue())
        self.assertNotIn("Montando a edição", log.getvalue())

    def test_exports_attested_art_and_omits_workshop_sidecars_and_personal_saves(self):
        sprite = "Graphics/Characters/BW1_boy_save.png"
        png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR" + b"fixture dimensions"
        self.p.rebind_transport(sprite, png)
        sidecars = (".nomedia", ".nosearch", "gamepad.json", "keymap.json",
                    "logs.txt", "Data/blue-android-runtime.txt")
        for rel in sidecars:
            self.p.base.put(rel, b"disposable local runtime file")
        source_save = self.p.base.root / self.p.base.save
        original = source_save.read_bytes()
        seen = []
        result = self.publish(lambda name, size: seen.append(name))
        self.assertEqual(seen[-2:], ["Game.exe", hc.READY])
        self.assertEqual((self.dest/sprite).read_bytes(), png)
        for path in sidecars:
            self.assertFalse((self.dest/path).exists())
            self.assertEqual((self.p.base.root/path).read_bytes(), b"disposable local runtime file")
        self.assertFalse((self.dest/self.p.base.save).exists())
        self.assertEqual(source_save.read_bytes(), original)
        cfg = json.loads((self.dest/"mkxp.json").read_bytes())
        self.assertTrue(cfg["dataPathApp"].startswith("Android Verificacao "))
        self.assertFalse(result["stable_installed"] or result["native_play_verified"])
