"""No downloads, no game processes, and no real installation are used here."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import io
import os
import stat
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from qa.mapid_lab import kanto_playtest_gen9_input as source


class FakeArchive:
    def __init__(self, content, *, links=1, file_id=81):
        self.raw = content
        self.wire = SimpleNamespace(st_mode=stat.S_IFREG, st_nlink=links, st_size=len(content),
              st_dev=5, st_ino=file_id, st_mtime_ns=19, st_ctime_ns=37, st_birthtime_ns=31)

    def lstat(self):
        return self.wire

    def open(self, mode):
        assert mode == "rb"
        stream = io.BytesIO(self.raw)
        stream.fileno = lambda: 789
        return stream


class InputAdapter(unittest.TestCase):
    def setUp(self):
        root = Path.cwd()
        self.projects = [root / "kqa" / name / "project" for name in ("recipe-a", "recipe-b")]
        self.archive = root / "kqa" / "source-archives" / source.FILENAME
        self.callback = Mock(return_value="kept")
        self.install = SimpleNamespace(run=self.callback)

    def exact(self, project):
        return [sys.executable, source.RESTORE_CALL, "--game-dir", project/"game", "--apply"]

    def env(self, project):
        return {"BLUE_GAME_DIR": str(project/"game"), "OTHER": "kept"}

    def test_same_archive_reauthenticated_for_two_exact_commands_only(self):
        ordinary = [sys.executable, "scripts/launch_game.py", "--prepare-only"]
        with patch.object(source, "authenticate", return_value=self.archive) as auth:
            for project in self.projects:
                env = self.env(project)
                with source.exact_restore_input(self.install,project,self.archive):
                    self.assertEqual(self.install.run(ordinary,project,env),"kept")
                    self.assertEqual(self.install.run(self.exact(project),project,env),"kept")
                self.assertIs(self.install.run,self.callback)
            self.assertEqual([call.args for call in auth.call_args_list],[(self.archive,), (self.archive,)])
        self.assertEqual(self.callback.call_count,4)
        for i,p in enumerate(self.projects):
            self.assertEqual(self.callback.call_args_list[i*2].args,(ordinary,p,self.env(p)))
            expected=[*self.exact(p),"--gen9-rar",self.archive]
            self.assertEqual(self.callback.call_args_list[i*2+1].args,(expected,p,self.env(p)))

    def test_missing_wrong_duplicate_and_path_drift_refuse(self):
        p=self.projects[0]
        cases=[
            (None,"did not consume"),
            ([*self.exact(p),"--work-dir","other"],"unexpected or repeated"),
            ([sys.executable,"./scripts/official_rules/restore.py","--game-dir",p/"game","--apply"],"unexpected or repeated"),
            (self.exact(self.projects[1]),"unexpected or repeated"),
        ]
        with patch.object(source,"authenticate",return_value=self.archive) as auth:
            for command,message in cases:
                with self.subTest(command=command), self.assertRaisesRegex(ValueError,message):
                    with source.exact_restore_input(self.install,p,self.archive):
                        if command is not None:
                            self.install.run(command,p,self.env(p))
            auth.assert_not_called()
            self.callback.assert_not_called()
            with self.assertRaisesRegex(ValueError,"unexpected or repeated"):
                with source.exact_restore_input(self.install,p,self.archive):
                    self.install.run(self.exact(p),p,self.env(p))
                    self.install.run(self.exact(p),p,self.env(p))
            auth.assert_called_once_with(self.archive)
            self.assertIs(self.install.run,self.callback)

    def test_changed_bytes_between_a_b_never_start_second_restore(self):
        with patch.object(source,"authenticate",side_effect=[self.archive,ValueError("hash drift")]):
            a,b=self.projects
            with source.exact_restore_input(self.install,a,self.archive):
                self.install.run(self.exact(a),a,self.env(a))
            with self.assertRaisesRegex(ValueError,"hash drift"):
                with source.exact_restore_input(self.install,b,self.archive):
                    self.install.run(self.exact(b),b,self.env(b))
        self.callback.assert_called_once()
        self.assertIs(self.install.run,self.callback)

    def test_size_magic_digest_links_and_open_identity_checked(self):
        baseline=b"Rar!\x1a\x07\x01\x00" + b"official bytes fixture"
        normal=FakeArchive(baseline)
        self.assertEqual(source.GEN9_BYTES,56_750_233)
        with patch("scripts.mapid_windows.deployment.all_parents",side_effect=lambda p:p), \
             patch.object(source,"GEN9_BYTES",len(baseline)), \
             patch.object(source,"GEN9_SHA",sha256(baseline).hexdigest()), \
             patch.object(os,"fstat",return_value=normal.wire):
            self.assertIs(source.authenticate(normal),normal)
            for bad,message in ((FakeArchive(baseline[:-1]),"size or regular"),
                                (FakeArchive(baseline,links=2),"size or regular"),
                                (FakeArchive(baseline,file_id=82),"changed before"),
                                (FakeArchive(b"!" + baseline[1:]),"signature"),
                                (FakeArchive(baseline[:-1] + b"!"),"SHA-256")):
                with self.subTest(message=message), self.assertRaisesRegex(ValueError,message):
                    source.authenticate(bad)

    def test_windows_cross_api_ctime_and_existing_guards(self):
        named = FakeArchive(b"current file").wire
        named.st_ctime_ns = named.st_birthtime_ns
        opened = SimpleNamespace(**{**vars(named), "st_ctime_ns": 211})
        with patch.object(os, "name", "nt"):
            self.assertTrue(source.same_open_file(named, opened))
            for key in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_nlink", "st_birthtime_ns"):
                with self.subTest(key=key):
                    altered = SimpleNamespace(**{**vars(opened), key: getattr(opened, key) + 1})
                    self.assertFalse(source.same_open_file(named, altered))
            missing = dict(vars(opened))
            del missing["st_birthtime_ns"]
            with self.assertRaisesRegex(ValueError, "creation time unavailable"):
                source.same_open_file(named, SimpleNamespace(**missing))

    def test_windows_distinct_ctime_does_not_allow_midread_handle_mutation(self):
        baseline=b"Rar!\x1a\x07\x01\x00" + b"official bytes fixture"
        good=FakeArchive(baseline)
        good.wire.st_ctime_ns=good.wire.st_birthtime_ns
        opened=SimpleNamespace(**{**vars(good.wire), "st_ctime_ns": 211})
        later=SimpleNamespace(**{**vars(opened), "st_ctime_ns": 212})
        with patch.object(os,"name","nt"), \
             patch("scripts.mapid_windows.deployment.all_parents",side_effect=lambda p:p), \
             patch.object(source,"GEN9_BYTES",len(baseline)), \
             patch.object(source,"GEN9_SHA",sha256(baseline).hexdigest()), \
             patch.object(os,"fstat",side_effect=[opened,later]):
            with self.assertRaisesRegex(ValueError,"identity or SHA-256"):
                source.authenticate(good)

    def test_real_binary_git_helper_matches_the_documented_source(self):
        workspace=Path(__file__).resolve().parents[2]
        sha=subprocess.check_output(["git","-C",str(workspace),"rev-parse","HEAD"],
                                    timeout=20).strip().decode("ascii")
        raw=source.read_helper_blob(workspace,sha)
        self.assertFalse(b"\r\n" in raw)
        self.assertEqual(sha256(raw).hexdigest(),source.HELPER_SHA256)
        compile(raw,"authenticated-helper","exec")
        fake_stream=raw.replace(b"\n",b"\r\n")
        official_run=subprocess.run
        def simulate(args, **kwargs):
            if args[4:6]==["cat-file","blob"]:
                return SimpleNamespace(stdout=fake_stream)
            return official_run(args,**kwargs)
        with patch.object(source.subprocess,"run",side_effect=simulate):
            with self.assertRaisesRegex(ValueError,"original Git bytes"):
                source.read_helper_blob(workspace,sha)
