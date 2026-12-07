"""Isolated Linux tests of the external-storage API, not Android FUSE."""
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import unittest

from qa.mapid_lab import android_integrated_compile_handoff as tr
from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import test_android_integrated_compile_receipt as fixture


class WorkshopTransport(unittest.TestCase):
    def setUp(self):
        base = fixture.CompileReceipt()
        self.addCleanup(base.doCleanups)
        base.setUp()
        self.base = base
        self.stage = base.root
        self.download = base.space / "Download"
        self.journal = base.space / "private-state"
        self.download.mkdir()
        self.journal.mkdir(mode=0o700)
        self.dest = self.download / base.root.name
        self.stable_save = self.download / "BlueMapID-Android-Integrado/Save/Game.rxdata"
        self.stable_save.parent.mkdir(parents=True)
        self.stable_save.write_bytes(b"synthetic stable-profile save")
        for rel in (cr.STAGE, cr.RECEIPT, cr.OUTPUT):
            (self.stage / rel).unlink()
        for rel, meta in base.owner["before_outputs"].items():
            old = b"old fixture " + rel.encode()
            self.assertEqual(cr.record(old), meta)
            base.put(rel, old)
        for mid in cr.KALOS_OPENING:
            rel = "Data/" + cr.map_file(mid)
            base.put(rel, base.files[rel])
        base.put(cr.ENGINE_REQUEST, b"compile")
        base.put("Data/types.dat", b"disposable stock data")
        base.put("PBS/trainers.txt", b"disposable trainer fixture")
        base.put("Plugins/Auto Multi Save/Auto Multi Save.rb", b"# stock script fixture\n")
        base.put("Plugins/Auto Multi Save/meta.txt", b"# stock plugin metadata fixture\n")
        base.put("Graphics/Tilesets/Blue.png", b"disposable graphics fixture")
        base.put("Audio/BGM/Theme.ogg", b"a" * (tr.CHUNK + 17))
        base.put("Fonts/Fixture.ttf", b"disposable fonts fixture")
        base.put("Data/blue-unused-qa.json", b"unrelated metadata")
        base.put("Data/GameSlot9.rxdata", b"disposable excluded save")
        base.put("Graphics/Tilesets/Blue.backup.png", b"excluded backup")
        base.put("PBS/.hidden.txt", b"excluded hidden file")
        base.put(".git/config", b"excluded metadata")
        (self.stage / "Data/Saves").symlink_to(self.stable_save.parent, target_is_directory=True)
        self.expected = self.builder()
        self.assertEqual(len(base.source["baseline_ids"]), 990)

    def builder(self):
        return tr.build_transport_inventory(self.stage, self.base.source, self.base.owner)

    def publish(self, **opts):
        return tr.publish_compiler_workshop(self.stage, self.download, self.journal,
                                            expected_source=self.base.source, expected_owner=self.base.owner,
                                            expected_transport=opts.pop("inventory", self.expected), **opts)

    @staticmethod
    def fields(path):
        st = path.stat()
        return st.st_ino, st.st_mtime_ns, path.read_bytes()

    def test_owned_export_marked_last_and_repeat_changes_nothing(self):
        private_save = self.stage / self.base.save
        stable = self.fields(self.stable_save)
        saved = self.fields(private_save)
        seen = []
        def checkpoint(rel, offset):
            if rel != tr.HANDOFF:
                self.assertFalse((self.dest / tr.HANDOFF).exists())
            seen.append(rel)
        status = self.publish(_checkpoint=checkpoint)
        self.assertEqual(seen[-2:], ["Game.exe", tr.HANDOFF])
        self.assertEqual(status["path"], self.dest)
        self.assertFalse(status["compiled"] or status["installable"])
        for rel in self.expected:
            self.assertEqual(cr.record((self.dest / rel).read_bytes()), self.expected[rel])
        marker = json.loads((self.dest / tr.HANDOFF).read_bytes())
        self.assertEqual(marker, {"schema": 1, "nonce": fixture.NONCE,
                                  "scope_digest": self.base.owner["scope_digest"],
                                  "transport_sha256": status["transport_sha256"],
                                  "file_count": len(self.expected)})
        for rel in (self.base.save, "Data/Saves", "Data/GameSlot9.rxdata", ".git", "PBS/.hidden.txt",
                    "Data/blue-unused-qa.json", "Graphics/Tilesets/Blue.backup.png"):
            self.assertFalse((self.dest / rel).exists(), rel)
        self.assertIn("Plugins/Auto Multi Save/Auto Multi Save.rb", self.expected)
        before = {p: self.fields(self.dest / p) for p in self.expected.keys() | {tr.HANDOFF}}
        self.assertEqual(self.publish()["bytes_appended"], 0)
        self.assertEqual(before, {p: self.fields(self.dest / p) for p in before})
        self.assertEqual(saved, self.fields(private_save))
        self.assertEqual(stable, self.fields(self.stable_save))

    def killed_export(self, leaf):
        config = self.base.space / "config.json"
        config.write_bytes(cr.canonical_json({"source": self.base.source, "owner": self.base.owner,
                                               "inventory": self.expected}))
        script = """import json,os,signal,sys
from qa.mapid_lab.android_integrated_compile_handoff import publish_compiler_workshop
stage, download, state, config, leaf = sys.argv[1:]
with open(config,'rb') as stream: m=json.load(stream)
def checkpoint(relative, at):
    if relative == leaf:
        os.kill(os.getpid(), signal.SIGKILL)
publish_compiler_workshop(stage,download,state,expected_source=m['source'],
    expected_owner=m['owner'],expected_transport=m['inventory'],_checkpoint=checkpoint)
"""
        result = subprocess.run([sys.executable, "-c", script, self.stage, self.download,
                                 self.journal, config, leaf], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr.decode())

    def test_sigkill_resumes_exact_prefix_in_place(self):
        leaf = "Audio/BGM/Theme.ogg"
        self.killed_export(leaf)
        output = self.dest / leaf
        before = output.stat()
        self.assertEqual(before.st_size, tr.CHUNK)
        self.assertFalse((self.dest / tr.HANDOFF).exists())
        completed = self.publish()
        self.assertEqual(output.stat().st_ino, before.st_ino)
        self.assertEqual(self.fields(output)[2], (self.stage / leaf).read_bytes())
        self.assertEqual(completed["bytes_appended"], sum(a["size"] for a in self.expected.values()) -
                         tr.CHUNK + (self.dest / tr.HANDOFF).stat().st_size)

    def test_sigkill_during_final_marker_resumes_same_marker_without_rewriting(self):
        self.killed_export(tr.HANDOFF)
        partial = self.fields(self.dest / tr.HANDOFF)
        self.assertEqual(self.publish()["bytes_appended"], 0)
        self.assertEqual(self.fields(self.dest / tr.HANDOFF), partial)

    def test_matching_name_and_existing_file_are_never_adopted(self):
        self.dest.mkdir()
        sentinel = self.dest / "Game.exe"
        sentinel.write_bytes((self.stage / "Game.exe").read_bytes())
        before = self.fields(sentinel)
        with self.assertRaises(FileExistsError):
            self.publish()
        self.assertEqual(self.fields(sentinel), before)
        self.assertFalse((self.dest / tr.HANDOFF).exists())

    def test_refuses_interrupted_prefix_tamper_without_overwrite(self):
        leaf = "Audio/BGM/Theme.ogg"
        self.killed_export(leaf)
        output = self.dest / leaf
        with output.open("r+b") as stream:
            stream.write(b"x")
        before = self.fields(output)
        with self.assertRaisesRegex(ValueError, "interrupted bytes do not match"):
            self.publish()
        self.assertEqual(self.fields(output), before)
        self.assertFalse((self.dest / tr.HANDOFF).exists())

    def test_reject_symlink_hardlink_case_and_unattested_map(self):
        outside = self.stable_save
        bogus = self.stage / "Graphics/linked.png"
        bogus.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "linked"):
            self.builder()
        bogus.unlink()
        os.link(outside, bogus)
        with self.assertRaisesRegex(ValueError, "linked"):
            self.builder()
        bogus.unlink()
        self.base.put("Graphics/tilesets/Alias.png", b"alias to an existing folder")
        with self.assertRaisesRegex(ValueError, "case or hierarchy collision"):
            self.builder()
        (self.stage / "Graphics/tilesets/Alias.png").unlink()
        self.base.put("Data/Map00001.rxdata", b"foreign map")
        with self.assertRaisesRegex(ValueError, "unattested numbered map"):
            self.builder()

    def test_changed_source_and_explicit_saves_are_refused_before_public_creation(self):
        inflated = deepcopy(self.expected)
        inflated["Data/GameSlot9.rxdata"] = cr.record(b"disposable excluded save")
        with self.assertRaises(ValueError):
            self.publish(inventory=inflated)
        self.assertFalse(self.dest.exists())
        self.base.put("Audio/BGM/Theme.ogg", b"unexpected new audio")
        with self.assertRaisesRegex(ValueError, "private transport inventory changed"):
            self.publish()
        self.assertFalse(self.dest.exists())

    def test_preimage_and_request_match_attestation(self):
        self.base.put(cr.CACHE, b"changed orphan preimage")
        with self.assertRaisesRegex(ValueError, "differs from its attestation"):
            self.builder()
        self.base.put(cr.CACHE, b"old fixture " + cr.CACHE.encode())
        self.base.put(cr.REQUEST, b"wrong request")
        with self.assertRaisesRegex(ValueError, "differs from its attestation"):
            self.builder()
        self.assertFalse(self.dest.exists())

    def test_only_private_lock_is_taken_and_public_rename_is_not_used(self):
        from unittest.mock import patch
        true_open = tr.os.open
        true_flock = tr.fcntl.flock
        true_replace = tr.os.replace
        def check_replace(*args, **kwargs):
            fd = kwargs["src_dir_fd"]
            self.assertIn(str(self.journal), os.readlink("/proc/self/fd/" + str(fd)))
            self.assertEqual(fd, kwargs["dst_dir_fd"])
            return true_replace(*args, **kwargs)
        def check_flock(fd, op):
            self.assertIn(str(self.journal), os.readlink("/proc/self/fd/" + str(fd)))
            return true_flock(fd, op)
        with patch.object(tr.os, "open", side_effect=true_open), \
             patch.object(tr.os, "replace", side_effect=check_replace), \
             patch.object(tr.fcntl, "flock", side_effect=check_flock), \
             patch.object(tr.os, "link", side_effect=AssertionError("no link")), \
             patch.object(tr.os, "rename", side_effect=AssertionError("no rename")):
            self.assertEqual(self.publish()["path"], self.dest)

        lock = self.journal / ("workshop-export-" + fixture.NONCE) / tr.LOCK
        with lock.open("r+b") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, "another private workshop"):
                self.publish()


if __name__ == "__main__":
    unittest.main()
