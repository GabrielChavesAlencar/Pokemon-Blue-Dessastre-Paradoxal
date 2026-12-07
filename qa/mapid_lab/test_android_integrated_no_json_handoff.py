"""The JoiPlay runtime may not provide Ruby JSON."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from qa.mapid_lab.android_integrated_compile_boundary import handoff_ruby
from qa.mapid_lab.android_integrated_compile_receipt import canonical_json


class HandoffWithoutJson(unittest.TestCase):
    def test_accepted_canonical_and_rejected_invalid_cases(self):
        nonce, scope = "a"*32, "b"*64
        state = dict(file_count=29048, nonce=nonce, schema=1, scope_digest=scope,
                     transport_sha256="c"*64)
        exact = canonical_json(state)
        bad = [
            None, exact.strip(), exact+b"\n", exact+b"\x00", exact+b"x"*513,
            json.dumps(state).encode()+b"\n", b"\xff"+exact,
            exact.replace(b'"schema":1', b'"schema":1,"schema":1'),
            exact.replace(b'"file_count":29048', b'"file_count":"29048"'),
            canonical_json(dict(state, file_count=1018)),
            canonical_json(dict(state, file_count=65537)),
            canonical_json(dict(state, nonce="d"*32)),
            canonical_json(dict(state, scope_digest="d"*64)),
            canonical_json(dict(state, transport_sha256="g"*64)),
        ]
        code = ('raise "fixture already loaded JSON" if defined?(JSON)' + "\n"
                + handoff_ruby(nonce, scope)
                + 'puts(android_mapid_verified_handoff ? "yes" : "no")')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"Data/blue-mapid-android-integrated-handoff.json"
            path.parent.mkdir()
            for blob in [exact, canonical_json(dict(state, file_count=1019)),
                         canonical_json(dict(state, file_count=65536)), *bad]:
                path.unlink(missing_ok=True)
                if blob is not None:
                    path.write_bytes(blob)
                result = subprocess.run(["ruby","-e",code],cwd=tmp,
                                        capture_output=True,check=True,timeout=5)
                self.assertEqual(result.stdout, b"no\n" if blob in bad else b"yes\n",blob)
            path.unlink()
            target = path.with_name("outside.json")
            target.write_bytes(exact)
            path.symlink_to(target)
            result = subprocess.run(["ruby","-e",code],cwd=tmp,
                                    capture_output=True,check=True,timeout=5)
            self.assertEqual(result.stdout,b"no\n")
