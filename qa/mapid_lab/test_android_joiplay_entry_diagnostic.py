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


    def test_archive_contains_only_read_only_probe_and_stops(self):
        from qa.mapid_lab.android_integrated_script_bridge import entries
        from qa.mapid_lab.android_joiplay_entry_diagnostic import probe_archive
        nonce, scope = "a"*32, "b"*64
        [stub, (idx, name, code)] = entries(probe_archive(nonce, scope))
        self.assertEqual(stub, (0, b"Diagnostic", b"# MapID diagnostic only\n"))
        self.assertEqual((idx, name), (1, b"Main"))
        for disallowed in (b"File.binwrite", b"Compiler.main", b"load_data", b"require", b"IO.write"):
            self.assertNotIn(disallowed, code)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / (PREFIX + nonce)
            markers = root / "Data"
            markers.mkdir(parents=True)
            (root/REQUEST).write_bytes((nonce+","+scope).encode())
            (markers/"blue-mapid-android-integrated-handoff.json").write_bytes(canonical_json(dict(
                file_count=29048, nonce=nonce, schema=1, scope_digest=scope, transport_sha256="c"*64)))
            result = subprocess.run(["ruby", "-e", code.decode("ascii")], cwd=root, capture_output=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"relativo=111; oficina=00", result.stderr)
            self.assertEqual(len(list(markers.iterdir())), 2)


    def test_actual_markers_must_match_the_regenerated_archive_and_scope(self):
        from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
        from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE, OWNER, record
        from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement, UpgradePlan, handoff
        from qa.mapid_lab.android_joiplay_entry_diagnostic import checked_probe_inputs

        owner = dict(nonce="a"*32, scope_digest="b"*64)
        archive, request = b"expected regenerated archive", b"a"*32+b","+b"b"*64
        files = {ARCHIVE:record(archive), REQUEST:record(request)}
        marker = handoff(owner, files)
        plan = UpgradePlan(owner, files, "c"*64, (Replacement(ARCHIVE, None, archive),
                           Replacement(OWNER, None, b"owner"), Replacement(HANDOFF, None, marker)))
        self.assertEqual(checked_probe_inputs(plan, archive, request, marker),
                         (owner["nonce"], owner["scope_digest"]))
        with self.assertRaisesRegex(ValueError, "public compiler differs"):
            checked_probe_inputs(plan, b"stale archive", request, marker)
        wrong_owner = dict(owner, scope_digest="d"*64)
        wrong_request = b"a"*32+b","+b"d"*64
        wrong_marker = handoff(wrong_owner, dict(files, **{REQUEST:record(wrong_request)}))
        with self.assertRaisesRegex(ValueError, "public request differs"):
            checked_probe_inputs(plan, archive, wrong_request, wrong_marker)
        with self.assertRaisesRegex(ValueError, "public handoff differs"):
            checked_probe_inputs(plan, archive, request, wrong_marker)
