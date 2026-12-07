"""Synthetic bytes only, including the exact Android workshop acquire call."""
import ast
from contextlib import contextmanager
import hashlib
import multiprocessing
import os
from pathlib import Path
import signal
import tempfile
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_source as johto


@contextmanager
def absent_link():
    before = os.link
    del os.link
    try:
        yield
    finally:
        os.link = before


def interrupted_child(cache, expected):
    def kill_writer(fd, raw, offset):
        os.write(fd, raw[:223])
        os.fsync(fd)
        os.kill(os.getpid(), signal.SIGKILL)
    with absent_link(), patch.object(johto, "_append_verified", kill_writer):
        johto.acquire(cache, fetch=lambda:expected)


class AuthoredCachePortability(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="johto-source-fixture-only-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.cache = self.root/"blue-mapid-johto-cache"
        self.cache.mkdir(mode=0o700)
        self.raw = johto.MAGIC+b"synthetic immutable author-cache bytes" * 155
        digest = hashlib.sha256(self.raw).hexdigest()
        for k,v in {"SIZE":len(self.raw),"SHA256":digest,"CACHE_NAME":f"johto-author-{digest[:12]}.7z"}.items():
            ctx = patch.object(johto,k,v)
            ctx.start()
            self.addCleanup(ctx.stop)
        self.final = self.cache/johto.CACHE_NAME

    def unexpected(self):
        self.fail("the verified cache must not re-download")

    def test_literal_workshop_call_succeeds_without_os_link(self):
        repo = Path(__file__).resolve().parents[2]
        tree = ast.parse((repo/"qa/mapid_lab/android_integrated_workshop.py").read_text())
        call = next(x for x in ast.walk(tree) if isinstance(x,ast.Assign) and
            isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Attribute) and
            isinstance(x.value.func.value,ast.Name) and x.value.func.value.id=="johto" and x.value.func.attr=="acquire")
        env = {"johto":johto,"cache":self.cache,"fetch_johto":lambda:self.raw,"termux":True}
        with absent_link():
            exec(compile(ast.Module(body=[call],type_ignores=[]),"<exact workshop acquire call>","exec"),env)
            self.assertEqual(env["archive"],self.final)
            self.assertEqual(johto.acquire(self.cache, fetch=self.unexpected),self.final)
        self.assertEqual(self.final.read_bytes(),self.raw)

    def genuine_interrupt(self):
        p = multiprocessing.get_context("fork").Process(target=interrupted_child,args=(self.cache,self.raw))
        p.start()
        p.join(15)
        if p.is_alive():
            p.kill()
            p.join()
        self.assertEqual(p.exitcode,-signal.SIGKILL)
        self.assertEqual(self.final.read_bytes(),self.raw[:223])

    def test_sigkill_resumes_own_prefix_without_fetch_or_replacement(self):
        self.genuine_interrupt()
        inode = self.final.stat().st_ino
        with absent_link():
            self.assertEqual(johto.acquire(self.cache,fetch=self.unexpected),self.final)
        self.assertEqual(self.final.stat().st_ino,inode)
        self.assertEqual(self.final.read_bytes(),self.raw)

    def test_refuses_tampered_or_unowned_prefix(self):
        self.final.write_bytes(self.raw[:19])
        self.final.chmod(0o600)
        with absent_link(), self.assertRaisesRegex(johto.SourceError,"sem propriedade"):
            johto.acquire(self.cache,fetch=self.unexpected)
        self.assertEqual(self.final.read_bytes(),self.raw[:19])
        self.final.unlink()
        self.genuine_interrupt()
        modified = b"x"+self.raw[1:223]
        self.final.write_bytes(modified)
        with absent_link(), self.assertRaisesRegex(johto.SourceError,"não bate"):
            johto.acquire(self.cache,fetch=self.unexpected)
        self.assertEqual(self.final.read_bytes(),modified)

    def test_rejects_indirect_path_wrong_hash_and_unprivate_cache(self):
        other = self.root/"protected"
        other.write_bytes(self.raw)
        other.chmod(0o600)
        self.final.symlink_to(other)
        with absent_link(), self.assertRaises(OSError):
            johto.acquire(self.cache,fetch=self.unexpected)
        self.assertEqual(other.read_bytes(),self.raw)
        self.final.unlink()
        with absent_link(), self.assertRaisesRegex(johto.SourceError,"SHA-256"):
            johto.acquire(self.cache,fetch=lambda:self.raw[:-1]+b"x")
        self.assertFalse(self.final.exists())
        self.cache.chmod(0o755)
        with absent_link(), self.assertRaisesRegex(johto.SourceError,"modo 0700"):
            johto.acquire(self.cache,fetch=self.unexpected)

    def test_unmodified_default_still_uses_the_existing_hardlink_path(self):
        self.cache.chmod(0o755)
        with patch.object(os,"link",wraps=os.link) as link:
            self.assertEqual(johto.acquire(self.cache,fetch=lambda:self.raw),self.final)
        self.assertEqual(link.call_count,1)
        self.assertEqual(self.final.read_bytes(),self.raw)
