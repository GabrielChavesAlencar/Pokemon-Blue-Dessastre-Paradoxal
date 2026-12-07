import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from qa.mapid_lab.android_integrated_compile_boundary import COMPILED_FILES, OUTPUTS, output_ruby

NONCE="a"*32
SCOPE="b"*64
LIMIT=[42,2,2,1,20]


class CompilerOutputAttestation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/"Data").mkdir()
        self.expected={}
        for index,name in enumerate(COMPILED_FILES):
            payload=(f"detached fixture {index}\0".encode())*(index+1)
            (self.root/name).write_bytes(payload)
            self.expected[name]={"size":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}

    def run_emitter(self):
        return subprocess.run([shutil.which("ruby"),"-e",f"counts={LIMIT}\n"+output_ruby(NONCE,SCOPE)],
                              cwd=self.root,capture_output=True,timeout=20)

    def test_runtime_hashes_and_exact_scope(self):
        r=self.run_emitter()
        self.assertEqual(r.returncode,0,r.stderr)
        path=self.root/OUTPUTS
        old=path.read_bytes()
        self.assertEqual(json.loads(old),dict(schema=1,nonce=NONCE,scope_digest=SCOPE,counts=LIMIT,files=self.expected))
        self.assertEqual(old,(json.dumps(json.loads(old),sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii"))
        self.assertNotEqual(self.run_emitter().returncode,0)
        self.assertEqual(path.read_bytes(),old)

    def test_missing_output_fails_before_emission(self):
        (self.root/COMPILED_FILES[1]).unlink()
        self.assertNotEqual(self.run_emitter().returncode,0)
        self.assertFalse((self.root/OUTPUTS).exists())

    def test_link_refused_even_if_bytes_match(self):
        name=self.root/COMPILED_FILES[2]
        real=name.with_suffix(".source")
        name.rename(real)
        name.symlink_to(real)
        self.assertNotEqual(self.run_emitter().returncode,0)
        self.assertFalse((self.root/OUTPUTS).exists())

    def test_reject_invalid_owner_tokens(self):
        with self.assertRaises(ValueError):
            output_ruby("x"*32,SCOPE)
        with self.assertRaises(ValueError):
            output_ruby(NONCE,"g"*64)
