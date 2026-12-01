"""Exercise raw blob pinning without Windows, network, or any actual game."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"qa/kalos_r07_native"))
from canonical_sources import Pin, expected_bytes, git_binary, put_exact, require_head


class CanonicalBlob(unittest.TestCase):
    def test_binary_retrieval_versus_crlf_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            repo,shelf=root/"checkout",root/"shelf"
            repo.mkdir()
            shelf.mkdir()
            git_binary(repo,"init","-q")
            git_binary(repo,"config","core.autocrlf","false")
            name="fixture.rb"
            raw="module Test\n  X='espécie'\nend\n".encode()
            (repo/name).write_bytes(raw)
            git_binary(repo,"add","--",name)
            git_binary(repo,"-c","user.name=QA","-c","user.email=qa@example.invalid","-c","commit.gpgsign=false",
                       "commit","-q","-m","QA fixture only")
            head=git_binary(repo,"rev-parse","HEAD").decode().strip()
            blob=git_binary(repo,"rev-parse","HEAD:"+name).decode().strip()
            pin=Pin(name,blob,len(raw),sha256(raw).hexdigest())
            crlf=raw.replace(b"\n",b"\r\n")
            (repo/name).write_bytes(crlf)
            (shelf/name).write_bytes(crlf)
            require_head(repo,head)
            self.assertEqual(expected_bytes(repo,head,pin),raw)
            put_exact(repo,shelf,pin,raw)
            self.assertEqual((repo/name).read_bytes(),crlf)
            self.assertEqual((shelf/name).read_bytes(),raw)
            self.assertRaisesRegex(ValueError,"Unexpected checked-out commit",require_head,repo,"1"*40)
            self.assertRaisesRegex(ValueError,"Unexpected Git object",expected_bytes,repo,head,replace(pin,blob="2"*40))
            self.assertRaisesRegex(ValueError,"Unexpected binary",expected_bytes,repo,head,replace(pin,sha="3"*64))
            self.assertRaisesRegex(ValueError,"Unexpected binary",expected_bytes,repo,head,replace(pin,size=0))
            stale=shelf/(name+".canonical-qa-tmp")
            stale.write_bytes(b"must not remove someone else's file")
            with self.assertRaises(FileExistsError):
                put_exact(repo,shelf,pin,raw)
            self.assertEqual(stale.read_bytes(),b"must not remove someone else's file")
