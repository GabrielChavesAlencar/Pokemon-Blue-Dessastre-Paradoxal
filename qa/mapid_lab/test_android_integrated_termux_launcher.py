import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from qa.mapid_lab.android_integrated_termux_launcher import status, PREFIX, HANDOFF, RECEIPT, ERROR
from qa.mapid_lab.android_integrated_compile_receipt import canonical_json


class StageDriver(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.owner=dict(nonce="a"*32,scope_digest="b"*64)
        self.target=self.root/(PREFIX+self.owner["nonce"])
        self.valid=dict(schema=1,file_count=1020,nonce=self.owner["nonce"],
                        scope_digest=self.owner["scope_digest"],transport_sha256="c"*64)

    def marker(self,v):
        p=self.target/HANDOFF
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(canonical_json(v))

    def test_wait_only_after_complete_handoff(self):
        self.assertEqual(status(self.root,self.owner),("transfer",self.target))
        self.target.mkdir()
        self.assertEqual(status(self.root,self.owner),("transfer",self.target))
        self.marker(self.valid)
        self.assertEqual(status(self.root,self.owner),("open_joiplay",self.target))
        (self.target/RECEIPT).write_bytes(b"detached")
        self.assertEqual(status(self.root,self.owner),("compile_output_unverified",self.target))
        (self.target/ERROR).write_bytes(b"detached error")
        self.assertEqual(status(self.root,self.owner),("compile_error",self.target))

    def test_foreign_and_unready_refused(self):
        for key,value in [("scope_digest","f"*64),("nonce","f"*32),("file_count",1),("transport_sha256","z"*64)]:
            self.marker(dict(self.valid,**{key:value}))
            with self.subTest(key=key), self.assertRaises(ValueError):
                status(self.root,self.owner)

    def test_corrupt_or_symlink_refused(self):
        self.marker(self.valid)
        p=self.target/HANDOFF
        raw=p.read_bytes()
        p.write_bytes(raw[:-1])
        with self.assertRaises(ValueError):
            status(self.root,self.owner)
        p.unlink()
        real=self.root/"foreign.json"
        real.write_bytes(raw)
        p.symlink_to(real)
        with self.assertRaises(ValueError):
            status(self.root,self.owner)
