from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase

from qa.mapid_lab.android_integrated_compile_boundary import PREFIX, REQUEST
from qa.mapid_lab.android_integrated_compile_receipt import canonical_json
from qa.mapid_lab.android_joiplay_entry_diagnostic import render_guard_probe


class TestJoiPlayEntryDiagnostic(TestCase):
    def test_each_bit_is_independent_and_no_file_is_written(self):
        nonce, scope = "a"*32, "b"*64
        token = (nonce+","+scope).encode()
        marker = canonical_json(dict(file_count=29048, nonce=nonce, schema=1, scope_digest=scope, transport_sha256="c"*64))
        code = render_guard_probe(nonce, scope) + "puts android_mapid_guard_bits"
        with tempfile.TemporaryDirectory() as tmp:
            for correct in (True, False):
                folder = Path(tmp)/(PREFIX+(nonce if correct else "d"*32))
                (folder/"Data").mkdir(parents=True)
                request = folder/REQUEST
                handoff = folder/"Data/blue-mapid-android-integrated-handoff.json"
                for request_bytes in (token, token+b"\n", None):
                    for handoff_bytes in (marker, marker.rstrip(b"\n"), None):
                        for f, blob in ((request, request_bytes), (handoff, handoff_bytes)):
                            f.unlink(missing_ok=True)
                            if blob is not None:
                                f.write_bytes(blob)
                        before = {p.name:p.read_bytes() for p in (folder/"Data").iterdir()}
                        expected = "".join(str(int(x)) for x in (correct,request_bytes==token,handoff_bytes==marker))
                        result = subprocess.run(["ruby","-e",code], cwd=folder, capture_output=True,
                                                check=True, timeout=5, text=True)
                        self.assertEqual(result.stdout, expected+"\n")
                        self.assertEqual({p.name:p.read_bytes() for p in (folder/"Data").iterdir()},before)
