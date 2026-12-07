"""A real SIGKILL on disposable Linux and same-directory continuation."""
import hashlib
import io
import json
import multiprocessing
import os
from pathlib import Path
import signal
import tempfile
import unittest
from unittest.mock import patch

from qa.mapid_lab import android_integrated_update_transaction as tx
from qa.mapid_lab.android_integrated_update_identity import CHANNEL, STABLE_DIR, identity


def manifest(n, content):
    return {
        "format": 1, "channel": CHANNEL, "base": "f" * 40, "release": n,
        "files": {rel: {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                  for rel, raw in content.items()},
    }


def worker(game, private, target, payload, sender, stop_phase):
    def checkpoint(phase, rel):
        if phase == stop_phase:
            sender.send((phase, rel))
            while True:
                signal.pause()

    tx.apply_update(game, private, target, lambda rel: io.BytesIO(payload[rel]),
                    checkpoint=checkpoint)


class DeltaTransaction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="mapid-delta-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.game = self.tmp / STABLE_DIR
        self.private = self.tmp / "private"
        self.game.mkdir()
        self.private.mkdir(mode=0o700)
        self.payload_a = {"Data/Map1000.rxdata": b"old-geo", "Data/Retired.dat": b"retire-me",
                          "Audio/BGM/theme.ogg": b"big fixed cached track"}
        self.payload_b = {"Data/Map1000.rxdata": b"new-geo", "Data/New.dat": b"new",
                          "Audio/BGM/theme.ogg": self.payload_a["Audio/BGM/theme.ogg"]}
        self.a, self.b = manifest(1, self.payload_a), manifest(2, self.payload_b)
        for name, raw in self.payload_a.items():
            dest = self.game / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        self.save = self.game / "MapID-Android-Saves/Game.rxdata"
        self.save.parent.mkdir()
        self.sentinel = b"synthetic-only save payload"
        self.save.write_bytes(self.sentinel)
        self.save_inode = self.save.stat().st_ino
        self.audio_inode = (self.game / "Audio/BGM/theme.ogg").stat().st_ino
        self.game_inode = self.game.stat().st_ino
        self.fetched = []
        tx.provision_fixture(self.game, self.private, self.a)

    def fetch(self, rel):
        self.fetched.append(rel)
        return io.BytesIO(self.payload_b[rel])

    def never_fetch(self, rel):
        self.fail("unexpected fetch of " + rel)

    def inspect(self):
        return json.loads((self.private / "version.json").read_text())

    def cut(self, phase):
        ctx = multiprocessing.get_context("fork")
        receiver, sender = ctx.Pipe(duplex=False)
        child = ctx.Process(target=worker,
                            args=(self.game, self.private, self.b, self.payload_b, sender, phase))
        child.start()
        sender.close()
        try:
            self.assertTrue(receiver.poll(15), "worker never reached the actual fault boundary")
            seen = receiver.recv()
        finally:
            receiver.close()
            child.kill()
            child.join(5)
        self.assertEqual(child.exitcode, -signal.SIGKILL)
        return seen

    def assert_preserved(self):
        self.assertEqual(self.save.read_bytes(), self.sentinel)
        self.assertEqual(self.save.stat().st_ino, self.save_inode)
        self.assertEqual(self.game.stat().st_ino, self.game_inode)
        self.assertEqual((self.game / "Audio/BGM/theme.ogg").stat().st_ino, self.audio_inode)

    def assert_b(self):
        for name, raw in self.payload_b.items():
            self.assertEqual((self.game / name).read_bytes(), raw)
        self.assertFalse((self.game / "Data/Retired.dat").exists())
        self.assertEqual(self.inspect()["build"], identity(self.b))
        self.assertFalse((self.private / "journal.json").exists())
        self.assert_preserved()

    def test_direct_delta_and_zero_io_noop_on_same_path(self):
        accessed = []
        inspect = tx._inspect

        def record(fd, key):
            accessed.append(key)
            return inspect(fd, key)

        with patch.object(tx, "_inspect", new=record):
            result = tx.apply_update(self.game, self.private, self.b, self.fetch)
        self.assertEqual(self.fetched, ["Data/Map1000.rxdata", "Data/New.dat"])
        self.assertEqual((result["received"], result["mutations"], result["no_op"]), (10, 3, False))
        self.assertEqual(set(accessed), set(self.payload_a) | set(self.payload_b))
        self.assert_b()
        receipt_inode = (self.private / "version.json").stat().st_ino
        with patch.object(tx, "_write_atomic", side_effect=AssertionError("unexpected write")):
            second = tx.apply_update(self.game, self.private, self.b, self.never_fetch)
        self.assertEqual((second["received"], second["mutations"], second["no_op"]), (0, 0, True))
        self.assertEqual(receipt_inode, (self.private / "version.json").stat().st_ino)
        self.assert_b()

    def test_real_sigkill_after_first_change_resumes_without_rewriting_it(self):
        self.assertEqual(self.cut("asset"), ("asset", "Data/Map1000.rxdata"))
        self.assertEqual(self.inspect()["build"], identity(self.a))
        self.assertTrue((self.private / "journal.json").exists())
        self.assertFalse((self.game / "Data/New.dat").exists())
        done = self.game / "Data/Map1000.rxdata"
        self.assertEqual(done.read_bytes(), self.payload_b["Data/Map1000.rxdata"])
        inode = done.stat().st_ino
        result = tx.apply_update(self.game, self.private, self.b, self.never_fetch)
        self.assertEqual((result["received"], result["mutations"], result["resumed"]), (0, 2, True))
        self.assertEqual(done.stat().st_ino, inode)
        self.assert_b()

    def test_real_sigkill_after_receipt_only_cleans_private_journal(self):
        self.assertEqual(self.cut("committed"), ("committed", ""))
        self.assertEqual(self.inspect()["build"], identity(self.b))
        self.assertTrue((self.private / "journal.json").exists())
        incoming = (self.game / "Data/New.dat").stat().st_ino
        result = tx.apply_update(self.game, self.private, self.b, self.never_fetch)
        self.assertEqual((result["received"], result["mutations"], result["no_op"]), (0, 0, True))
        self.assertEqual(incoming, (self.game / "Data/New.dat").stat().st_ino)
        self.assert_b()

    def test_wrong_payload_aborts_before_game_writes(self):
        def bad(rel):
            return io.BytesIO(self.payload_b[rel] if rel.endswith(".rxdata") else b"BAD")

        with self.assertRaisesRegex(ValueError, "payload hash or size"):
            tx.apply_update(self.game, self.private, self.b, bad)
        self.assertEqual(self.inspect()["build"], identity(self.a))
        self.assertFalse((self.private / "journal.json").exists())
        for name, raw in self.payload_a.items():
            self.assertEqual((self.game / name).read_bytes(), raw)
        # The one valid staged blob is reused without fetch even though no journal yet.
        result = tx.apply_update(self.game, self.private, self.b, self.fetch)
        self.assertEqual(self.fetched, ["Data/New.dat"])
        self.assertEqual(result["received"], 3)
        self.assert_b()

    def test_unowned_file_prevents_update_without_network(self):
        dest = self.game / "Data/New.dat"
        dest.write_bytes(b"keeper")
        with self.assertRaisesRegex(ValueError, "would overwrite an unowned file"):
            tx.apply_update(self.game, self.private, self.b, self.never_fetch)
        self.assertEqual(dest.read_bytes(), b"keeper")
        self.assertEqual(self.inspect()["build"], identity(self.a))
        self.assert_preserved()

    def test_escape_by_symlink_or_hardlink_refused(self):
        outside = self.tmp / "external"
        outside.mkdir()
        external = outside / "raw.dat"
        external.write_bytes(b"outside")
        p = self.payload_b | {"Untrusted/foo.dat": b"stray"}
        b = manifest(2, p)
        (self.game / "Untrusted").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(OSError):
            tx.apply_update(self.game, self.private, b, self.never_fetch)
        (self.game / "Untrusted").unlink()
        os.link(external, self.game / "Data/New.dat")
        with self.assertRaisesRegex(ValueError, "aliased"):
            tx.apply_update(self.game, self.private, self.b, self.never_fetch)
        self.assertEqual(external.read_bytes(), b"outside")
        self.assertFalse((outside / "foo.dat").exists())
        self.assertFalse((self.private / "journal.json").exists())
        self.assert_preserved()

    def test_unexpected_state_or_wrong_target_refused_on_resume(self):
        self.cut("asset")
        future = manifest(3, self.payload_b)
        with self.assertRaisesRegex(ValueError, "exact requested edition and target"):
            tx.apply_update(self.game, self.private, future, self.never_fetch)
        first = self.game / "Data/Map1000.rxdata"
        first.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "unexpected intermediate"):
            tx.apply_update(self.game, self.private, self.b, self.never_fetch)
        self.assertEqual(self.inspect()["build"], identity(self.a))
        self.assertEqual(first.read_bytes(), b"tampered")
        self.assertFalse((self.game / "Data/New.dat").exists())
        self.assert_preserved()

    def test_lock_is_private_and_refuses_a_second_writer(self):
        # Acquire the same lock independently without opening any game file.
        with tx._locked(self.game, self.private):
            with self.assertRaisesRegex(ValueError, "already locked"):
                tx.apply_update(self.game, self.private, self.b, self.never_fetch)
        self.assert_preserved()
