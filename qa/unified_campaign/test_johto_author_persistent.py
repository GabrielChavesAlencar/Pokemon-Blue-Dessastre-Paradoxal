"""Private cache and early-phase contract; no device, donor network or real game."""
import hashlib
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from qa.unified_campaign import johto_author_persistent as persistent
from qa.unified_campaign import johto_author_source as author


class PersistentJohtoSource(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix="synthetic-johto-persistent-")
        self.addCleanup(area.cleanup)
        self.home = Path(area.name).resolve()
        self.raw = author.MAGIC+b"synthetic immutable author data"*122
        self.pin = hashlib.sha256(self.raw).hexdigest()
        self.final_name = f"johto-author-{self.pin[:12]}.7z"
        for name,value in (("SHA256",self.pin),("SIZE",len(self.raw)),("CACHE_NAME",self.final_name)):
            ctx=patch.object(author,name,value)
            ctx.start()
            self.addCleanup(ctx.stop)
        for path in (self.home/".cache", self.home/".cache"/persistent.NAMESPACE,
                     self.home/".cache"/persistent.NAMESPACE/"author-archives"):
            path.mkdir(mode=0o700)
        self.key_parent=self.home/".cache"/persistent.NAMESPACE/"author-archives"/"johto"
        self.expected=self.key_parent/self.pin/self.final_name

    def no_fetch(self):
        self.fail("a complete original archive must not be downloaded again")

    def test_first_fetch_new_session_and_revision_share_same_exact_inode(self):
        def simulate_session(revision, number, fetch):
            old=self.home/".cache"/persistent.NAMESPACE/revision/f"session-{number}"/"scratch"
            old.mkdir(parents=True,mode=0o700)
            ignored=old/self.final_name
            ignored.write_bytes(b"untrusted legacy scratch")
            return persistent._acquire_for_home(self.home,fetch), ignored
        count = []
        def fetch():
            count.append("fetch")
            return self.raw
        with patch.object(os,"link",side_effect=AssertionError("no hard links")):
            archive,legacy_a=simulate_session("a"*40,1,fetch)
            inode=archive.stat().st_ino
            again,legacy_b=simulate_session("b"*40,2,self.no_fetch)
        self.assertEqual((archive,again),(self.expected,self.expected))
        self.assertEqual(inode,again.stat().st_ino)
        self.assertEqual(again.read_bytes(),self.raw)
        self.assertEqual(count,["fetch"])
        self.assertEqual(legacy_a.read_bytes(),legacy_b.read_bytes())

    def test_refuses_modified_owned_bytes_without_refetch_or_touching_them(self):
        ok=persistent._acquire_for_home(self.home,lambda:self.raw)
        self.assertEqual(ok,self.expected)
        wrong = self.raw[:-1]+b"x"
        ok.write_bytes(wrong)
        with self.assertRaisesRegex(author.SourceError,"SHA-256"):
            persistent._acquire_for_home(self.home,self.no_fetch)
        self.assertEqual(ok.read_bytes(),wrong)

    def test_even_exact_legacy_bytes_not_adopted_into_unowned_cache(self):
        self.key_parent.mkdir(mode=0o700)
        self.expected.parent.mkdir(mode=0o700)
        self.expected.write_bytes(self.raw)
        self.expected.chmod(0o600)
        with self.assertRaisesRegex(author.SourceError,"sem recibo"):
            persistent._acquire_for_home(self.home,self.no_fetch)
        self.assertEqual(self.expected.read_bytes(),self.raw)
        self.assertFalse((self.key_parent/("."+self.pin+".owner.json")).exists())

    def test_early_source_error_stops_later_assembly_with_exact_termux_entry(self):
        stages=[]
        def prepare_fixture():
            stages.append("early Johto preflight")
            source=persistent.acquire_verified_termux_johto()
            stages.append("expensive Kanto")
            return source
        bad=lambda:self.raw[:-1]+b"x"
        with patch.object(Path,"home",return_value=self.home), \
             patch.object(persistent,"HOME",re.compile(re.escape(str(self.home)))), \
             patch.object(author,"download",side_effect=bad):
            with self.assertRaisesRegex(author.SourceError,"SHA-256"):
                prepare_fixture()
        self.assertEqual(stages,["early Johto preflight"])
        self.assertFalse(self.expected.exists())

    def test_bounded_transport_retry_but_no_hash_or_origin_retry(self):
        waits=[]
        failure=HTTPError("https://fixture.invalid",503,"simulated temporary",{},None)
        with patch.object(author,"download",side_effect=[failure,TimeoutError(),self.raw]) as fetch:
            self.assertEqual(persistent.retry_verified_original(wait=waits.append),self.raw)
            self.assertEqual(fetch.call_count,3)
        self.assertEqual(waits,[2,6])
        for refusal in (author.SourceError("origem recusada"), self.raw[:-1]+b"x"):
            opts={"side_effect":refusal} if isinstance(refusal,Exception) else {"return_value":refusal}
            with patch.object(author,"download",**opts) as fetch:
                with self.assertRaises(author.SourceError):
                    persistent.retry_verified_original(wait=self.fail)
                self.assertEqual(fetch.call_count,1)

    def test_lock_and_indirect_cache_fail_without_fetch(self):
        with persistent.owned_hash_cache(self.home) as path:
            self.assertEqual(path,self.expected.parent)
            with self.assertRaisesRegex(author.SourceError,"Outra oficina"):
                persistent._acquire_for_home(self.home,self.no_fetch)
        self.expected.parent.rmdir()
        outside=self.home/"must-not-open"
        outside.mkdir(mode=0o700)
        self.expected.parent.symlink_to(outside,target_is_directory=True)
        with self.assertRaisesRegex(author.SourceError,"pasta privada"):
            persistent._acquire_for_home(self.home,self.no_fetch)
        self.assertFalse(any(outside.iterdir()))

    def test_historical_source_path_still_uses_default_hardlink(self):
        disposable=self.home/"windows-style-disposable"
        disposable.mkdir()
        with patch.object(os,"link",wraps=os.link) as link:
            out=author.acquire(disposable,fetch=lambda:self.raw)
        self.assertEqual(link.call_count,1)
        self.assertEqual(out.read_bytes(),self.raw)
